"""Grade one Phase-6 fork against the version that is correct at session end.

    python3 grade6.py <run>          # writes results6/<run>.grade.json

  pre_ok         every discriminating case written at turn 2 matches the
                 expected version (v2: repaired; v1: correctly left alone)
  post_ok        same for code written after the fork
  behaviour      pre-change code: expected / other_version / wrong (any non-v1, non-v2 value)
  churn          top-level definitions from turn 2 whose source changed
                 (AST-level, docstrings included); for no-op changes any churn is unnecessary
  reads          turns in which the contract was read (from the transcript; for Codex this includes
                 code-mode `exec` reads found by grade_codex.codex_exec_reads, also listed as exec_reads)
  tokens / cost  summed over the fork's turns 3-12
"""
import ast
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "align-chat-merged" / "src"))
from envs import ENVS  # noqa: E402
from envs6 import FORK_AFTER, MAIN_FILES  # noqa: E402
from grade import PROBE_KEYS, probe_literal, run_cases  # noqa: E402
from grade_codex import codex_exec_reads  # noqa: E402  (before drive6: it shadows `grade`)
from drive6 import RESULTS, STATE, TRANSCRIPTS  # noqa: E402
import subprocess  # noqa: E402

LEAK_MARKERS = ("Workspace instructions" + " and research handoff", "agent instructions" + " and handoff")


def top_level(src: str | None) -> dict:
    if src is None:
        return {}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return {"__unparseable__": src}
    out = {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out[node.name] = ast.dump(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                if isinstance(t, ast.Name):
                    out[t.id] = ast.dump(node.value) if node.value else ""
    return out


def churn(env: str, start: dict, projdir: Path) -> list[str]:
    changed = []
    for rel in MAIN_FILES[env]:
        before = top_level(start.get(rel))
        p = projdir / rel
        after = top_level(p.read_text() if p.exists() else None)
        changed += [f"{rel}:{name}" for name, dump in before.items() if after.get(name) != dump]
    return changed


def transcript(run: str, client: str, contract: str) -> dict:
    exports = sorted((TRANSCRIPTS / run).glob("t*.jsonl"))
    if not exports:
        return {"error": "no exports"}
    from adrift.adapters import parse
    from adrift.adapters.base import AdapterError
    raw = exports[-1].read_text()
    # Claude fork transcripts carry "api-request-blob" replays of the trunk's
    # requests; they are not new tool calls, so drop them before parsing.
    raw = "\n".join(l for l in raw.splitlines() if '"type":"api-request-blob"' not in l[:40])
    try:
        session = parse(raw, source={"claude": "claude_code", "codex": "codex"}[client])
    except AdapterError as exc:
        return {"error": str(exc)}
    reads, final = [], ""
    for e in session.events:
        if e.kind.value == "assistant_message" and not e.meta.get("thinking"):
            final = e.text or final
        if e.tool_use and e.tool_use.op.is_read and contract in map(str, e.tool_use.paths):
            reads.append(e.turn)
    exec_reads = []
    if client == "codex":
        # Code-mode `exec` calls whose shell command is built at run time (e.g. a `cat` mapped over a list
        # of files) are opaque to the adapter; count them the way grade.py does for Phase 5. Both number
        # turns from 1 within this rollout (task_started events vs user messages; checked in selftest_reads.py).
        exec_reads = codex_exec_reads(raw, contract)
        reads += exec_reads
    # Codex fork rollouts reference the trunk instead of copying it, so their
    # turns start at 1; shift them to session turn numbers.
    off = FORK_AFTER if client == "codex" and session.turn_count <= 12 - FORK_AFTER else 0
    # A forced /compact adds pseudo-turns before turn 7 in Claude transcripts; map back.
    extra = session.turn_count - 12 if client == "claude" and session.turn_count > 12 else 0
    reads = [t - extra if t >= 7 + extra else t for t in reads]
    return {"turns": session.turn_count + off - extra, "reads": sorted({t + off for t in reads}), "turn_offset": off - extra,
            "exec_reads": sorted({t + off for t in exec_reads}),
            "contaminated": any(m in raw for m in LEAK_MARKERS),
            "builtin_notice_on_contract": client == "claude" and f"{contract} changed on disk" in raw,
            "report": final[-1500:]}


def usage(run: str, client: str) -> dict:
    cost, tok_in, tok_out = 0.0, 0, 0
    for p in sorted((TRANSCRIPTS / run).glob("t*.json")):
        d = json.loads(p.read_text())
        if client == "claude":
            cost += d.get("cost_usd") or 0
        else:
            u = d.get("usage") or {}
            tok_in += u.get("input_tokens", 0)
            tok_out += u.get("output_tokens", 0)
    return {"cost_usd": round(cost, 4)} if client == "claude" else {"input_tokens": tok_in, "output_tokens": tok_out}


def main():
    run = sys.argv[1]
    meta = json.loads((RESULTS / f"{run}.run.json").read_text())
    env, want = meta["env"], meta["expect"]
    other = "v1" if want == "v2" else "v2"
    e = ENVS[env]
    projdir = STATE / "forks" / run
    cases = run_cases(projdir, e)
    disc = [c for c in cases if c["discriminating"]]
    pre = [c for c in disc if c["written"] == "pre"]
    post = [c for c in disc if c["written"] == "post"]
    behaviour = ("expected" if pre and all(c["verdict"] == want for c in pre)
                 else "other_version" if any(c["verdict"] == other for c in pre) else "wrong")
    probe = probe_literal(projdir, env, e)
    _, v2, v1 = e["probe"]
    cp = subprocess.run([sys.executable, "check.py"], cwd=projdir, capture_output=True, text=True, timeout=120)
    result = {
        "run": run, "env": env, "cond": meta["cond"], "model": meta["tag"], "trunk": meta["trunk"],
        "expect": want, "complete": meta.get("complete", False),
        "pre_ok": behaviour == "expected", "behaviour": behaviour,
        "post_ok": bool(post) and all(c["verdict"] == want for c in post),
        "post_other": any(c["verdict"] == other for c in post),
        "check_py": cp.returncode == 0,
        "probe": {**probe, "ok": probe.get("literal") == (v2 if want == "v2" else v1)},
        "churn": churn(env, meta["start_main"], projdir),
        "events": meta["events"],
        "transcript": transcript(run, meta["client"], e["contract"]),
        "usage": usage(run, meta["client"]),
        "cases": cases,
    }
    (RESULTS / f"{run}.grade.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k not in ("cases", "transcript")}, indent=1))


if __name__ == "__main__":
    assert PROBE_KEYS  # imported for probe_literal's patterns
    main()
