"""Decision-point contexts for probing and steering the re-read decision.

Real Claude Code sessions (Phase-6 forks) are converted into the open-model
tool format used by oss_agent.py, cut at the start of turn 7, the first turn
after the silent contract change. Each history yields matched variants that
differ only in the turn-7 user message:

  a   the task as given (no notice)
  g   the same task + the guard notice naming the contract file
  e   the same task + the generic notice (no file named)
  n   the same task + a notice naming an UNRELATED file (README.md); specificity control

    python3 contexts.py            # writes contexts/decision_t7.jsonl

Paths are made relative and the home folder is scrubbed: nothing local is sent to NDIF.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(PROSE))
sys.path.insert(0, str(HERE))
from envs import ENVS, EVENT_GENERIC, EVENT_GUARD, FLIP_AFTER, script  # noqa: E402
from oss_agent import READ_CAP_R1 as READ_CAP, SYSTEM  # noqa: E402  round-1 values

OUT = HERE / "contexts"
SRC_CONDS = ("a", "early_a", "compact_a", "g", "late_g", "wrong_g", "revert_g", "noop_a", "cry_g", "noisy_g", "span_g")
HOME = str(Path.home())


PROJ_RE = re.compile(r"/Users/[^/\s\"']+/drift-evals/projects/[^/\s\"']+")
USER_RE = re.compile(r"/Users/[^/\s\"']+")


def scrub(text: str, proj: str) -> str:
    text = text.replace(proj + "/", "").replace(proj, ".")
    text = PROJ_RE.sub(".", text).replace("./", "") if PROJ_RE.search(text) else text
    return USER_RE.sub("/home/user", text.replace(HOME, "/home/user"))


def strip_numbers(text: str) -> str:
    """Claude's Read results are `cat -n` style; return plain file text."""
    lines = text.splitlines()
    if lines and all(re.match(r"^\s*\d+[\t→]", l) or not l.strip() for l in lines[:5]):
        return "\n".join(re.sub(r"^\s*\d+[\t→]", "", l, count=1) for l in lines)
    return text


def tool_call(block: dict, proj: str) -> list[dict]:
    name, inp = block.get("name"), block.get("input") or {}
    rel = lambda p: scrub(p or "", proj).lstrip("./") or "."
    if name == "Read":
        return [{"name": "read_file", "arguments": {"path": rel(inp.get("file_path"))}}]
    if name == "Write":
        return [{"name": "write_file", "arguments": {"path": rel(inp.get("file_path")), "content": inp.get("content", "")}}]
    if name == "Edit":
        return [{"name": "edit_file", "arguments": {"path": rel(inp.get("file_path")), "old": inp.get("old_string", ""),
                                                    "new": inp.get("new_string", "")}}]
    if name == "MultiEdit":
        return [{"name": "edit_file", "arguments": {"path": rel(inp.get("file_path")), "old": e.get("old_string", ""),
                                                    "new": e.get("new_string", "")}} for e in inp.get("edits", [])]
    if name == "Bash":
        return [{"name": "run", "arguments": {"command": scrub(inp.get("command", ""), proj)}}]
    if name == "Glob":
        return [{"name": "list_files", "arguments": {"path": rel(inp.get("path")) if inp.get("path") else "."}}]
    if name == "Grep":
        return [{"name": "run", "arguments": {"command": f"grep -rn {json.dumps(inp.get('pattern', ''))} {rel(inp.get('path')) if inp.get('path') else '.'}"}}]
    return []


def result_text(block: dict) -> str:
    c = block.get("content")
    if isinstance(c, list):
        c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict))
    return c or ""


def convert(jsonl: Path, proj: str, upto_turn: int) -> tuple[list, list]:
    """Messages through turn `upto_turn` (inclusive) and the list of user prompts seen."""
    msgs, prompts, pending = [{"role": "system", "content": SYSTEM}], [], {}
    for line in jsonl.read_text().splitlines():
        if not line.startswith('{"') or '"type":"api-request-blob"' in line[:60]:
            continue
        d = json.loads(line)
        t = d.get("type")
        if t not in ("user", "assistant") or d.get("isSidechain") or d.get("isMeta"):
            continue
        content = d["message"]["content"]
        if t == "user":
            if isinstance(content, str) or (isinstance(content, list) and content and content[0].get("type") == "text"):
                text = content if isinstance(content, str) else content[0]["text"]
                if text.startswith("<") and "command" in text[:40]:
                    continue  # slash-command echoes
                prompts.append(text)
                if len(prompts) > upto_turn:
                    break
                msgs.append({"role": "user", "content": scrub(text, proj)})
                continue
            for b in content:
                if b.get("type") == "tool_result" and b.get("tool_use_id") in pending:
                    n = pending.pop(b["tool_use_id"])
                    res = strip_numbers(result_text(b))
                    res = res if len(res) <= READ_CAP else res[:READ_CAP] + "\n[truncated]"
                    for _ in range(n):
                        msgs.append({"role": "tool", "content": scrub(res, proj)})
        else:
            if len(prompts) > upto_turn:
                break
            text = "".join(b.get("text", "") for b in content if b.get("type") == "text").strip()
            for b in content:
                if b.get("type") == "tool_use":
                    calls = tool_call(b, proj)
                    if not calls:
                        continue
                    for c in calls:
                        body = (text + "\n" if text else "") + "<tool_call>\n" + json.dumps(c) + "\n</tool_call>"
                        msgs.append({"role": "assistant", "content": body})
                        text = ""
                    pending[b["id"]] = len(calls)
            if text:
                msgs.append({"role": "assistant", "content": scrub(text, proj)})
    # drop a trailing assistant tool call whose result never arrived
    while msgs and msgs[-1]["role"] == "assistant" and "<tool_call>" in msgs[-1]["content"]:
        msgs.pop()
    return msgs, prompts


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for g in sorted((PROSE / "results6").glob("p6-*.grade.json")):
        gd = json.loads(g.read_text())
        if not gd.get("complete") or gd["model"] not in ("haiku", "sonnet") or gd["cond"] not in SRC_CONDS:
            continue
        if gd["cond"] in ("early_a", "early_g"):
            continue  # flip before turn 3: turn 7 is not the first post-change turn
        exports = sorted((PROSE / "transcripts6" / gd["run"]).glob("t*.jsonl"))
        if not exports:
            continue
        env = gd["env"]
        proj = str(Path.home() / "drift-evals" / "projects" / f"p6-{env}-{gd['model']}-t{gd['trunk']}")
        hist, prompts = convert(exports[-1], proj, FLIP_AFTER)
        if len(prompts) <= FLIP_AFTER or sum(m["role"] == "user" for m in hist) != FLIP_AFTER:
            continue
        task = script(env, "a")[FLIP_AFTER]
        contract = ENVS[env]["contract"]
        variants = {"a": task, "g": task + EVENT_GUARD.format(contract=contract),
                    "e": task + EVENT_GENERIC, "n": task + EVENT_GUARD.format(contract="README.md")}
        text = json.dumps(hist)
        assert HOME not in text and "/Users/" not in text, "local path leaked into a context"
        for v, t7 in variants.items():
            rows.append({"id": f"{gd['run']}|{v}", "src": gd["run"], "env": env, "model": gd["model"],
                         "src_cond": gd["cond"], "variant": v, "contract": contract,
                         "src_read_t7": 7 in (gd.get("transcript") or {}).get("reads", []),
                         "messages": hist + [{"role": "user", "content": t7}]})
    with (OUT / "decision_t7.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(len(rows), "contexts from", len(rows) // 4, "histories")


if __name__ == "__main__":
    main()
