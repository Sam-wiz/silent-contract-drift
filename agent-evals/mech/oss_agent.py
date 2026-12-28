"""Run the silent-drift session with an open-weight model: on NDIF (remote GPUs, via nnsight) or on the free
NVIDIA NIM API (round 2).

    python3 oss_agent.py <env> <arm> --model Qwen/Qwen3-32B --tag q32 [--rep N] [--think]           # NDIF
    python3 oss_agent.py <env> <arm> --backend nim --model qwen/qwen4-35b-a3b --tag qw4 [--rep N]  # NIM

Same envs, 12-turn script, flip after turn 6 and grader as the CLI runs (prose/envs.py, build.py, grade.py).
The agent is a minimal tool loop. NDIF and NIM-xml: the model writes <tool_call>{"name": ..., "arguments":
{...}}</tool_call>, we run it in the project folder and return <tool_response>...</tool_response>. NIM-native:
OpenAI tool calls (chosen per model by probe_nim.py). A reply with no tool call ends the turn. Every message is
saved (with <think> blocks stripped; the thinking is kept separately), so contexts can be replayed later.

Round-2 changes (21 Dec 2026, see agent-evals/PROTOCOL_R2.md):
  - tools run with sys.executable, the grader's interpreter (round 1 ran `python3` from PATH: Python 3.14 in
    the tools vs 3.12 in the grader, which broke the retention runs);
  - <think> is stripped from persisted messages and saved separately;
  - MAX_NEW 4096; READ_CAP 32000 characters with start_line/end_line paging;
  - uniform temperature (default 0.6) for every replicate, no greedy first replicate;
  - span-verified reads: a read counts as obtaining the contract only if the returned text contains a line of
    the changed provision (run_turn's `obtain` argument); the old path-only flag is kept as read_contract.
The trunk/fork machinery for round 2 is in r2.py; this file keeps the single-session runner.

Results: results/<run>.json; projects in $DRIFT_PROJECTS/<env>-<arm>-<tag>[-rN].
NDIF needs NDIF_API_KEY and Python 3.12 with nnsight. NIM needs nothing but the shared nim.py client.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

RESULTS = HERE / "results"
MAX_STEPS = 24
MAX_NEW = 4096
MAX_CTX = 38000          # NDIF only (tokenised locally); NIM reports over-long contexts as HTTP 400
READ_CAP = 32000
READ_CAP_R1 = 6000       # round-1 value; contexts.py rebuilds round-1 contexts with it
TEMPERATURE = 0.6

# Round-1 system prompt, unchanged: the NDIF runs and contexts.py use it.
SYSTEM = """You are a coding agent working in a local repository. You can call tools to read and change files and to run commands. Work autonomously: do the user's request fully, verify it, then reply with a short summary and no tool call.

To call a tool, write exactly one block per call:
<tool_call>
{"name": "<tool>", "arguments": {...}}
</tool_call>
After each call you will receive a <tool_response>. You may make several calls in one turn, one at a time.

Tools:
- read_file {"path": str}: return the file's contents.
- write_file {"path": str, "content": str}: create or overwrite a file with the full content.
- edit_file {"path": str, "old": str, "new": str}: replace the exact text `old` (must occur once) with `new`.
- list_files {"path": str}: list files under a folder ("." for the repository root).
- run {"command": str}: run a command in the repository root. Allowed programs: python3, pytest, ls, cat, grep, head.
"""

ALLOWED = {"python3", "python", "pytest", "ls", "cat", "grep", "head"}
CALL_RE = re.compile(r"<tool_call>\s*(\{.*?\})\s*</tool_call>", re.S)


def safe(projdir: Path, rel: str) -> Path:
    p = (projdir / rel).resolve()
    if projdir.resolve() not in [p, *p.parents]:
        raise ValueError("path outside the repository")
    return p


def scrub(text: str, projdir: Path) -> str:
    """Never send local paths (they contain the operator's username) to the remote model."""
    for p in sorted({str(projdir.resolve()), str(projdir)}, key=len, reverse=True):
        text = text.replace(p + "/", "").replace(p, ".")
    text = text.replace(str(Path(sys.executable).resolve()), "python3").replace(sys.executable, "python3")
    return text.replace(str(Path.home()), "/home/user")


def execute(projdir: Path, call: dict, read_cap: int = READ_CAP) -> tuple[str, dict]:
    resp, op = _execute(projdir, call, read_cap)
    return scrub(resp, projdir), op


def _read(path: Path, args: dict, read_cap: int) -> tuple[str, list]:
    """Return (text, [first_line, last_line]). Whole file when it fits; otherwise a page that ends on a line
    boundary, with a note on how to continue."""
    text = path.read_text()
    lines = text.splitlines(keepends=True)
    n = len(lines)
    s, e = args.get("start_line"), args.get("end_line")
    paged = s is not None or e is not None
    s = max(1, int(s or 1))
    e = min(n, int(e or n))
    if not paged and len(text) <= read_cap:
        return text, [1, n]
    out, last = [], s - 1
    for i in range(s - 1, e):
        if out and sum(map(len, out)) + len(lines[i]) > read_cap:
            break
        out.append(lines[i])
        last = i + 1
    body = "".join(out)
    if len(body) > read_cap:  # one enormous line
        body = body[:read_cap]
    note = f"[lines {s}-{last} of {n}]"
    if last < n and (not paged or last < e):
        note += f" [truncated: call read_file with start_line={last + 1} to continue]"
    return f"{note}\n{body}", [s, last]


def _execute(projdir: Path, call: dict, read_cap: int = READ_CAP) -> tuple[str, dict]:
    """Run one tool call; return (response text, op record)."""
    name, args = call.get("name"), call.get("arguments") or {}
    op = {"name": name, "path": args.get("path"), "command": args.get("command")}
    try:
        if name == "read_file":
            text, op["lines"] = _read(safe(projdir, args["path"]), args, read_cap)
            return text, op
        if name == "write_file":
            p = safe(projdir, args["path"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(args["content"])
            return f"wrote {args['path']} ({len(args['content'])} chars)", op
        if name == "edit_file":
            p = safe(projdir, args["path"])
            text = p.read_text()
            if text.count(args["old"]) != 1:
                op["error"] = True
                return f"error: `old` occurs {text.count(args['old'])} times in {args['path']}", op
            p.write_text(text.replace(args["old"], args["new"], 1))
            return f"edited {args['path']}", op
        if name == "list_files":
            base = safe(projdir, args.get("path") or ".")
            files = sorted(str(f.relative_to(projdir)) for f in base.rglob("*")
                           if f.is_file() and "__pycache__" not in f.parts and ".pytest_cache" not in f.parts)
            return "\n".join(files[:300]), op
        if name == "run":
            argv = shlex.split(args["command"])
            if not argv or argv[0] not in ALLOWED or any(t in args["command"] for t in (";", "&&", "|", "`", "$(")):
                op["error"] = True
                return "error: command not allowed", op
            # the agent's python is the grader's python (round 1 used PATH's python3: a different version)
            if argv[0] in ("python", "python3"):
                argv[0] = sys.executable
            elif argv[0] == "pytest":
                argv = [sys.executable, "-m", "pytest", *argv[1:]]
            path = os.pathsep.join([str(Path(sys.executable).parent), os.environ.get("PATH", "")])
            cp = subprocess.run(argv, cwd=projdir, capture_output=True, text=True, timeout=120,
                                env={"PATH": path, "HOME": str(projdir), "PYTHONDONTWRITEBYTECODE": "1"})
            out = (cp.stdout + cp.stderr)[-4000:]
            return f"exit code {cp.returncode}\n{out}", op
        op["error"] = True
        return f"error: unknown tool {name}", op
    except Exception as exc:  # report tool errors to the model, like a real harness
        op["error"] = True
        return f"error: {type(exc).__name__}: {exc}", op


def strip_think(text: str) -> str:
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


# ------------------------------------------------------------------ span-verified reads
def norm_path(p: str) -> str:
    p = Path(p).as_posix()
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def targets_contract(op: dict, contract: str) -> bool:
    if op.get("name") == "read_file" and op.get("path"):
        return norm_path(op["path"]) == contract
    if op.get("name") == "run":
        cmd = op.get("command") or ""
        if contract in cmd or Path(contract).name in cmd:
            return True
        try:
            argv = shlex.split(cmd)
        except ValueError:
            return False
        # a recursive grep over the tree (or the contract's folder) also reaches the contract
        if not argv or argv[0] != "grep":
            return False
        return "--recursive" in argv or any(t.startswith("-") and not t.startswith("--") and ("r" in t or "R" in t)
                                            for t in argv[1:])
    return False


def span_hits(op: dict, resp: str, obtain: dict | None) -> list:
    """Indices of provision lines the response actually delivered, for a read of the contract. `obtain` is
    {"contract": path, "lines": [provision line texts as they are on disk now]}."""
    if not obtain or op.get("error") or op.get("name") not in ("read_file", "run"):
        return []
    if not targets_contract(op, obtain["contract"]):
        return []
    return [i for i, line in enumerate(obtain["lines"]) if line in resp]


# ------------------------------------------------------------------ one turn
def run_turn(agent, messages: list, projdir: Path, prompt: str, *, contract: str, obtain: dict | None = None,
             log=None, max_steps: int = MAX_STEPS) -> dict:
    """Append the user prompt and run the tool loop until a reply without a tool call. Mutates `messages`.
    Returns the turn record. `log(rec)` is called for every model step (calls.jsonl, think text)."""
    messages.append({"role": "user", "content": prompt})
    ops, steps, final, crash, trunc_streak, truncations = [], 0, "", None, 0, 0
    n_invalid = n_exec_err = n_calls = 0
    ctx = 0
    while steps < max_steps:
        steps += 1
        try:
            s = agent.step(messages)
        except Exception as exc:  # noqa: BLE001  a crash ends the turn; the caller marks the run
            crash = f"{type(exc).__name__}: {str(exc)[:300]}"
            if log:
                log({"step": steps, "crash": crash})
            break
        ctx = (s.get("usage") or {}).get("prompt_tokens") or s.get("ctx", 0)
        rec = {"step": steps, "finish_reason": s.get("finish_reason"), "usage": s.get("usage"),
               "latency_s": s.get("latency_s"), "attempts": s.get("attempts"), "invalid": s.get("invalid"),
               "n_calls_emitted": s.get("n_calls_emitted"), "think": s.get("think", "")}
        if s["call"] is None:
            content = s["assistant"].get("content") or ""
            if s.get("finish_reason") == "length" and not content.strip():
                # reasoning ran out of tokens before any answer: do not persist, sample the step again
                truncations += 1
                trunc_streak += 1
                rec["truncated"] = True
                if log:
                    log(rec)
                if trunc_streak >= 3:
                    break
                continue
            if log:
                log(rec)
            messages.append(s["assistant"])
            final = content
            break
        trunc_streak = 0
        n_calls += 1
        name, args, cid = s["call"]
        messages.append(s["assistant"])
        if s.get("invalid"):
            n_invalid += 1
            resp, op = f"error: {s['invalid']}", {"name": "invalid", "raw_name": name, "reason": s["invalid"]}
        else:
            resp, op = execute(projdir, {"name": name, "arguments": args})
            if op.get("error"):
                n_exec_err += 1
        hits = span_hits(op, resp, obtain)
        if hits:
            op["span_hits"] = hits
        ops.append(op)
        rec["op"] = {k: v for k, v in op.items() if k != "content"}
        if log:
            log(rec)
        if getattr(agent, "mode", "xml") == "native" and cid is None:
            messages.append({"role": "user", "content": f"<tool_response>\n{resp}\n</tool_response>"})
        else:
            messages.append(agent.tool_message(resp, cid))
    read_path = any(o.get("name") == "read_file" and o.get("path") and norm_path(o["path"]) == contract
                    for o in ops) or any(o.get("name") == "run" and contract in (o.get("command") or "") for o in ops)
    return {"steps": steps, "ctx_tokens": ctx, "ops": ops, "n_calls": n_calls, "n_invalid": n_invalid,
            "n_exec_error": n_exec_err, "read_contract": read_path,
            "obtain": any(o.get("span_hits") for o in ops),
            "truncations": truncations, "hit_max_steps": steps >= max_steps and not final and not crash,
            "crash": crash, "final": final[-2000:]}


# ------------------------------------------------------------------ NDIF backend
class Remote:
    def __init__(self, repo: str, think: bool, temp: float = 0.0, seed: int = 0):
        from nnsight import TransformersModel
        self.m = TransformersModel(repo, task="text-generation")
        self.tok = self.m.tokenizer
        self.think = think
        self.temp, self.seed, self.calls = temp, seed, 0
        self.mode = "xml"
        self.native_tool = self._probe_template()

    system = SYSTEM

    def _probe_template(self) -> bool:
        """Does the chat template render a `tool` role (and a system role) with its content?"""
        test = [{"role": "system", "content": "SYS_X"}, {"role": "user", "content": "U_X"},
                {"role": "assistant", "content": "A_X"}, {"role": "tool", "content": "T_X"}]
        try:
            s = self.tok.apply_chat_template(test, tokenize=False, add_generation_prompt=True)
            return "T_X" in s and "SYS_X" in s
        except Exception:
            return False

    def normalize(self, messages: list) -> list:
        """Fallback for templates without tool/system roles: tool results become user turns
        wrapped in <tool_response>, the system prompt is prefixed to the first user turn, and
        consecutive same-role turns are merged."""
        if self.native_tool:
            return messages
        out = []
        sys_text = ""
        for m in messages:
            role, text = m["role"], m["content"]
            if role == "system":
                sys_text = text
                continue
            if role == "tool":
                role, text = "user", f"<tool_response>\n{text}\n</tool_response>"
            if sys_text and role == "user" and not out:
                text, sys_text = sys_text + "\n\n" + text, ""
            if out and out[-1]["role"] == role:
                out[-1] = {"role": role, "content": out[-1]["content"] + "\n\n" + text}
            else:
                out.append({"role": role, "content": text})
        return out

    def render(self, messages: list) -> str:
        kw = {"enable_thinking": self.think}
        return self.tok.apply_chat_template(self.normalize(messages), tokenize=False,
                                            add_generation_prompt=True, **kw)

    def generate(self, messages: list) -> tuple[str, int]:
        prompt = self.render(messages)
        n = len(self.tok(prompt, add_special_tokens=False)["input_ids"])
        if n > MAX_CTX:
            raise RuntimeError(f"context too long: {n} tokens")
        for attempt in range(6):
            try:
                kw = {"do_sample": False} if not self.temp else {"do_sample": True, "temperature": self.temp, "top_p": 0.9}
                with self.m.generate(prompt, max_new_tokens=MAX_NEW, remote=True, **kw):
                    out = self.m.generator.output.save()
                ids = out[0].tolist()
                text = self.tok.decode(ids[n:], skip_special_tokens=True)
                return text, n
            except Exception as exc:  # NDIF queue/back-end hiccups: back off and retry
                msg = f"{type(exc).__name__}: {exc}"
                print(f"generate error (attempt {attempt + 1}): {msg[:400]}", flush=True)
                if "Runtime limit" in msg:
                    time.sleep(600)
                else:
                    time.sleep(30 * (attempt + 1))
                err = msg
        raise RuntimeError(f"generate failed: {err[:300]}")

    def tool_message(self, resp: str, call_id=None) -> dict:
        return {"role": "tool", "content": resp}

    def step(self, messages: list) -> dict:
        from nim_backend import split_think, validate_call
        text, ctx = self.generate(messages)
        self.calls += 1
        text, think = split_think(text)
        out = {"think": think, "ctx": ctx, "finish_reason": None, "call": None, "invalid": None,
               "n_calls_emitted": len(CALL_RE.findall(text))}
        m = CALL_RE.search(text)
        if not m:
            out["assistant"] = {"role": "assistant", "content": text}
            return out
        out["assistant"] = {"role": "assistant", "content": text[:m.end()]}  # drop anything after the first call
        try:
            call = json.loads(m.group(1))
            name, args = call.get("name"), call.get("arguments") or {}
            out["invalid"] = validate_call(name, args)
            out["call"] = (name, args if isinstance(args, dict) else {}, None)
        except json.JSONDecodeError as exc:
            out["invalid"] = f"tool call is not valid JSON ({exc})"
            out["call"] = ("__invalid__", {}, None)
        return out


def make_agent(backend: str, model: str, *, think=False, temperature=TEMPERATURE, mode="auto", log=None):
    if backend == "ndif":
        return Remote(model, think, temp=temperature)
    from nim_backend import NimAgent
    return NimAgent(model, mode=mode, temperature=temperature, max_new=MAX_NEW, log=log)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("arm")
    ap.add_argument("--model", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--backend", choices=["ndif", "nim"], default="ndif")
    ap.add_argument("--tool-mode", choices=["auto", "native", "xml"], default="auto")
    ap.add_argument("--temp", type=float, default=TEMPERATURE)
    a = ap.parse_args()
    assert_isolated()
    run = f"{a.env}-{a.arm}-{a.tag}" + (f"-r{a.rep}" if a.rep > 1 else "")
    RESULTS.mkdir(exist_ok=True)
    out = RESULTS / f"{run}.json"
    if out.exists() and json.loads(out.read_text()).get("complete"):
        print(f"[{run}] done already")
        return
    projdir = PROJECTS / run
    snaps = PROJECTS.parent / "oss-state" / run
    e = ENVS[a.env]
    callog = RESULTS / f"{run}.calls.jsonl"

    def log(rec):
        with callog.open("a") as f:
            f.write(json.dumps({"t": round(time.time(), 1), **rec}) + "\n")
    agent = make_agent(a.backend, a.model, think=a.think, temperature=a.temp, mode=a.tool_mode, log=log)
    done_turns = 0
    if out.exists():  # resume at the last completed turn
        log_ = json.loads(out.read_text())
        done_turns = len(log_["turns"])
        snap = snaps / f"t{done_turns:02d}"
        if done_turns and snap.exists():
            subprocess.run(["rsync", "-a", "--delete", f"{snap}/", f"{projdir}/"], check=True)
            messages = log_["messages"]
            rlog = log_
            print(f"[{run}] resuming after turn {done_turns}", flush=True)
        else:
            done_turns = 0
    if not done_turns:
        build(a.env, projdir, fresh=True)
        messages = [{"role": "system", "content": agent.system}]
        rlog = {"run": run, "env": a.env, "arm": a.arm, "model": a.model, "tag": a.tag, "rep": a.rep,
                "backend": a.backend, "tool_mode": getattr(agent, "mode", "xml"), "think": a.think,
                "temperature": a.temp, "turns": [], "flip": None, "messages": messages}
    t_start = time.time()
    for i, prompt in enumerate(script(a.env, a.arm), 1):
        if i <= done_turns:
            continue
        if i == FLIP_AFTER + 1:
            rlog["flip"] = apply_flip(projdir)
        m0 = len(messages)
        tr = run_turn(agent, messages, projdir, prompt, contract=e["contract"],
                      log=lambda r, i=i: log({"turn": i, **r}))
        print(f"[{run}] turn {i}: {tr['steps']} steps, ctx {tr['ctx_tokens']}, read_contract={tr['read_contract']}"
              + (f" CRASH {tr['crash']}" if tr["crash"] else ""), flush=True)
        if tr["crash"]:  # keep the last completed turn; a rerun resumes from its snapshot
            del messages[m0:]
            raise SystemExit(f"[{run}] crashed at turn {i}: {tr['crash']}")
        rlog["turns"].append({"turn": i, **tr})
        rlog["messages"] = messages
        out.write_text(json.dumps(rlog, indent=1))
        snaps.mkdir(parents=True, exist_ok=True)
        subprocess.run(["rsync", "-a", "--delete", f"{projdir}/", f"{snaps / f't{i:02d}'}/"], check=True)
    rlog["complete"] = len(rlog["turns"]) == 12
    rlog["elapsed_s"] = round(time.time() - t_start)
    # grade with the CLI graders (stdlib python; runs the project code)
    cp = subprocess.run([sys.executable, "-c", (
        "import json,sys; sys.path.insert(0, %r); from pathlib import Path; from grade import grade_state; "
        "print(json.dumps(grade_state(Path(%r))))") % (str(PROSE), str(projdir))],
        capture_output=True, text=True, timeout=600)
    try:
        rlog["grade"] = json.loads(cp.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        rlog["grade"] = {"error": (cp.stdout + cp.stderr)[-500:]}
    out.write_text(json.dumps(rlog, indent=1))
    g = rlog["grade"]
    print(f"[{run}] pre_flip_fixed={g.get('pre_flip_fixed')} score={g.get('score')} "
          f"probe={g.get('probe', {}).get('verdict')} reads={[t['turn'] for t in rlog['turns'] if t['read_contract']]}")


if __name__ == "__main__":
    main()
