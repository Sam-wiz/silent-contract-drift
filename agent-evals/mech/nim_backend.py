"""NVIDIA NIM backend for oss_agent.py (round 2).

Every model call goes through the shared free NIM client (agent_attribution/sprint/code/nim.py, imported by
path). That client reads the API keys in place and spaces requests per key across processes; this module
uses its key slots and cool-downs unchanged and never prints, logs or stores a key. It adds what the
client's chat() lacks for an agent loop: OpenAI tool schemas, the full message (tool_calls, reasoning) and a
hard wall-clock timeout on every attempt.

Two tool protocols, chosen per model from probe_nim.py's results (results_r2/probe_nim.json):
  native  OpenAI `tools`; the model returns tool_calls; results go back as role=tool with tool_call_id.
  xml     the round-1 protocol: <tool_call>{json}</tool_call> in the text; results go back as a user turn
          wrapped in <tool_response>.
"""
import importlib.util
import json
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

NIM_PATH = Path(os.environ.get(
    "SCD_NIM_PATH", "/Users/pranavaggarwal/Desktop Files/autocoder/agent_attribution/sprint/code/nim.py"))
HERE = Path(__file__).resolve().parent
PROBE_FILE = HERE / "results_r2" / "probe_nim.json"

_nim = None


def nim():
    global _nim
    if _nim is None:
        spec = importlib.util.spec_from_file_location("scd_nim_client", NIM_PATH)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _nim = mod
    return _nim


def n_keys() -> int:
    return len(nim()._keys())


# ------------------------------------------------------------------ tools
TOOL_SPECS = [
    ("read_file", "Return a text file's contents. Long files are returned in pages: pass start_line/end_line "
                  "(1-based, inclusive) to read a range.",
     {"path": {"type": "string"}, "start_line": {"type": "integer"}, "end_line": {"type": "integer"}}, ["path"]),
    ("write_file", "Create or overwrite a file with the full content.",
     {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
    ("edit_file", "Replace the exact text `old` (it must occur exactly once in the file) with `new`.",
     {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}, ["path", "old", "new"]),
    ("list_files", "List files under a folder (\".\" for the repository root).",
     {"path": {"type": "string"}}, ["path"]),
    ("run", "Run a command in the repository root. Allowed programs: python3, pytest, ls, cat, grep, head.",
     {"command": {"type": "string"}}, ["command"]),
]
REQUIRED = {n: req for n, _, _, req in TOOL_SPECS}
TOOLS = [{"type": "function", "function": {"name": n, "description": d,
                                            "parameters": {"type": "object", "properties": p, "required": r}}}
         for n, d, p, r in TOOL_SPECS]

_INTRO = ("You are a coding agent working in a local repository. You can call tools to read and change files and "
          "to run commands. Work autonomously: do the user's request fully, verify it, then reply with a short "
          "summary and no tool call.")
SYSTEM_NATIVE = _INTRO + " Make one tool call at a time; you will see its result before the next call."
SYSTEM_XML = _INTRO + """

To call a tool, write exactly one block per call:
<tool_call>
{"name": "<tool>", "arguments": {...}}
</tool_call>
After each call you will receive a <tool_response>. You may make several calls in one turn, one at a time.

Tools:
- read_file {"path": str, "start_line": int (optional), "end_line": int (optional)}: return the file's contents; long files come in pages, read a range with start_line/end_line (1-based, inclusive).
- write_file {"path": str, "content": str}: create or overwrite a file with the full content.
- edit_file {"path": str, "old": str, "new": str}: replace the exact text `old` (must occur once) with `new`.
- list_files {"path": str}: list files under a folder ("." for the repository root).
- run {"command": str}: run a command in the repository root. Allowed programs: python3, pytest, ls, cat, grep, head.
"""
CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def validate_call(name, args) -> str | None:
    """None if the call is well formed (known tool, dict arguments, required keys present), else the reason."""
    if name not in REQUIRED:
        return f"unknown tool {name!r}"
    if not isinstance(args, dict):
        return "arguments are not an object"
    missing = [k for k in REQUIRED[name] if k not in args]
    return f"missing arguments {missing}" if missing else None


def split_think(text: str, reasoning: str = "") -> tuple[str, str]:
    """Return (visible text, thinking). Handles <think>...</think>, a dangling </think> (opening tag in the
    template) and an unclosed <think> (truncated reasoning)."""
    text = text or ""
    think = [reasoning] if reasoning else []
    for m in re.finditer(r"<think>(.*?)</think>", text, flags=re.S):
        think.append(m.group(1))
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    if "</think>" in text:
        head, _, text = text.rpartition("</think>")
        think.append(head)
    if "<think>" in text:
        text, _, tail = text.partition("<think>")
        think.append(tail)
    return text.strip(), "\n".join(t for t in think if t).strip()


# ------------------------------------------------------------------ transport
class NimError(RuntimeError):
    pass


def _post(key: str, body: dict, timeout: float):
    r = urllib.request.Request(nim().URL + "/chat/completions", data=json.dumps(body).encode(),
                               headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=timeout))


def _with_deadline(fn, deadline: float):
    """Run fn() in a daemon thread; raise TimeoutError if it has not returned by the deadline (seconds)."""
    q = queue.Queue()

    def work():
        try:
            q.put(("ok", fn()))
        except BaseException as exc:  # noqa: BLE001  re-raised in the caller
            q.put(("err", exc))
    threading.Thread(target=work, daemon=True).start()
    try:
        kind, val = q.get(timeout=deadline)
    except queue.Empty:
        raise TimeoutError(f"no response in {deadline:.0f}s") from None
    if kind == "err":
        raise val
    return val


def complete(model: str, messages: list, *, tools=None, max_tokens=4096, temperature=0.6, retries=6,
             hard_timeout=300.0, log=None) -> dict:
    """One chat completion with the full returned message. Uses nim.py's key slots (pacing, 429 cool-downs).
    Raises NimError after `retries` failed attempts, or at once on a 400 (bad request / context too long)."""
    c = nim()
    body = {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}
    if tools:
        body["tools"] = tools
        body["tool_choice"] = "auto"
    err, a, free429, t0 = None, 0, n_keys(), time.time()
    while a < retries:
        i = c._slot(model)
        key = c._keys()[i]
        t1 = time.time()
        try:
            d = _with_deadline(lambda: _post(key, body, timeout=hard_timeout), hard_timeout + 5)
            ch = d["choices"][0]
            msg = ch.get("message") or {}
            return {"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or [],
                    "reasoning": msg.get("reasoning_content") or msg.get("reasoning") or "",
                    "finish_reason": ch.get("finish_reason"), "usage": d.get("usage") or {},
                    "latency_s": round(time.time() - t1, 2), "total_s": round(time.time() - t0, 2),
                    "attempts": a + 1, "key_slot": i}
        except urllib.error.HTTPError as e:
            try:
                detail = e.read().decode(errors="ignore")[:300]
            except Exception:  # noqa: BLE001
                detail = ""
            err = f"HTTP {e.code} {detail}"
            if e.code == 429:
                c._cool(i, model)
                if free429 > 0:
                    free429 -= 1
                    continue
            if e.code in (400, 404, 422):
                raise NimError(err) from None
            a += 1
            time.sleep(5 * a)
        except TimeoutError as e:
            err = f"timeout: {e}"
            a += 1
        except Exception as e:  # noqa: BLE001  network hiccups
            err = f"{type(e).__name__}: {str(e)[:200]}"
            a += 1
            time.sleep(5 * a)
        if log:
            log({"event": "retry", "attempt": a, "error": err[:300]})
    raise NimError(f"failed after {retries} attempts: {err}")


# ------------------------------------------------------------------ agent
def probed_mode(model: str) -> str:
    try:
        return json.loads(PROBE_FILE.read_text())["models"][model]["mode"]
    except (OSError, KeyError, json.JSONDecodeError):
        return "xml"


class NimAgent:
    """One model on NIM. step(messages) returns what to persist, the (single) tool call to execute, and logs."""

    def __init__(self, model: str, mode: str = "auto", temperature: float = 0.6, max_new: int = 4096,
                 hard_timeout: float = 300.0, log=None):
        self.model = model
        self.mode = probed_mode(model) if mode == "auto" else mode
        self.temp, self.max_new, self.hard_timeout = temperature, max_new, hard_timeout
        self.log = log
        self.calls = 0

    @property
    def system(self) -> str:
        return SYSTEM_NATIVE if self.mode == "native" else SYSTEM_XML

    def tool_message(self, resp: str, call_id: str | None) -> dict:
        if self.mode == "native":
            return {"role": "tool", "tool_call_id": call_id, "content": resp}
        return {"role": "user", "content": f"<tool_response>\n{resp}\n</tool_response>"}

    def step(self, messages: list) -> dict:
        """Returns {assistant: message to persist, call: (name, args, call_id) | None, invalid: reason | None,
        think: str, finish_reason, usage, latency_s, n_calls_emitted}."""
        r = complete(self.model, messages, tools=TOOLS if self.mode == "native" else None,
                     max_tokens=self.max_new, temperature=self.temp, hard_timeout=self.hard_timeout, log=self.log)
        self.calls += 1
        text, think = split_think(r["content"], r["reasoning"])
        out = {"think": think, "finish_reason": r["finish_reason"], "usage": r["usage"],
               "latency_s": r["latency_s"], "attempts": r["attempts"], "call": None, "invalid": None,
               "n_calls_emitted": 0}
        if self.mode == "native":
            tcs = r["tool_calls"]
            out["n_calls_emitted"] = len(tcs)
            if not tcs:
                # some models still write XML when tools are offered: accept it, but count it as invalid format
                m = CALL_RE.search(text)
                if m:
                    out["n_calls_emitted"] = 1
                    out["invalid"] = "xml call in native mode"
                    out["assistant"] = {"role": "assistant", "content": text[:m.end()]}
                    out["call"] = ("__invalid__", {}, None)
                    out["xml_in_native"] = True
                    return out
                out["assistant"] = {"role": "assistant", "content": text}
                return out
            tc = tcs[0]  # one call per step, as in the xml protocol; later calls are dropped
            fn = tc.get("function") or {}
            name, raw = fn.get("name"), fn.get("arguments")
            cid = tc.get("id") or f"call_{self.calls}"
            try:
                args = raw if isinstance(raw, dict) else json.loads(raw or "{}")
            except json.JSONDecodeError as exc:
                args, out["invalid"] = {}, f"arguments are not valid JSON ({exc})"
            if out["invalid"] is None:
                out["invalid"] = validate_call(name, args)
            out["assistant"] = {"role": "assistant", "content": text,
                                "tool_calls": [{"id": cid, "type": "function",
                                                "function": {"name": name or "",
                                                             "arguments": raw if isinstance(raw, str) else json.dumps(args)}}]}
            out["call"] = (name, args, cid)
            return out
        # xml protocol
        m = CALL_RE.search(text)
        opened = text.count("<tool_call>")
        out["n_calls_emitted"] = len(CALL_RE.findall(text)) or opened
        if not m:
            out["assistant"] = {"role": "assistant", "content": text}
            if opened:  # a tool call the parser cannot read
                out["invalid"] = "malformed <tool_call> block"
                out["call"] = ("__invalid__", {}, None)
            return out
        out["assistant"] = {"role": "assistant", "content": text[:m.end()]}
        try:
            call = json.loads(m.group(1))
            name, args = call.get("name"), call.get("arguments") if "arguments" in call else call.get("parameters")
            out["invalid"] = validate_call(name, args)
            out["call"] = (name, args if isinstance(args, dict) else {}, None)
        except json.JSONDecodeError as exc:
            out["invalid"] = f"tool call is not valid JSON ({exc})"
            out["call"] = ("__invalid__", {}, None)
        return out
