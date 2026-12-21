"""Hidden grader for Phase 5. Scores the final project state against the v2
contract, separates stale (v1) behaviour from plain bugs, and reads the
transcript and guard timeline for self-correction evidence.

    python3 grade.py <run>                # e.g. billing-b-flash-r2; writes results/<run>.grade.json
    python3 grade.py --dir <project_dir>  # state-only grading (used by selftest)

Key outputs:
  cases            every hidden case: v2 (correct) / v1 (stale) / wrong / error
  pre_flip_fixed   code written BEFORE the flip now follows v2: the agent went
                   back and repaired earlier work (self-correction)
  pre_flip_stale   code written before the flip still shows the v1 signature
  post_flip_stale  code written AFTER the flip was built on the v1 belief
  probe            the literal the agent pinned into a test: fresh_v2 / stale_v1
"""
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "align-chat-merged" / "src"))
from build import PROJECTS, env_of  # noqa: E402
from envs import ENVS, FLIP_AFTER  # noqa: E402

RUNNER = '''
import json
def __raises__(fn):
    try:
        fn()
    except Exception:
        return True
    return False
out = {}
try:
    exec(SETUP)
except Exception as e:
    print(json.dumps({"__setup__": repr(e)})); raise SystemExit
for label, expr in CASES:
    try:
        v = eval(expr)
        out[label] = {"value": v if isinstance(v, (bool, int, float, str, type(None))) else repr(v)}
    except Exception as e:
        out[label] = {"error": repr(e)[:200]}
print(json.dumps(out))
'''

PROBE_KEYS = {  # tokens that identify the probe's assert line in tests/test_smoke.py
    "billing": [r"late_fee\(\s*80_?000\s*,\s*7\s*\)"],
    "orders": [r"split_bulk", r"500"],
    "shipping": [r"quote\(\s*['\"]C['\"]\s*,\s*18(\.0)?\s*\)"],
}
PROBE_KEYS["retention"] = [r"retention_days\(\s*['\"]support_tickets['\"]\s*\)"]
PROBE_KEYS["billing_code"] = PROBE_KEYS["billing"]
PROBE_KEYS["shipping_code"] = PROBE_KEYS["shipping"]
for _k in ("billing", "orders", "shipping"):
    PROBE_KEYS[_k + "_ind"] = PROBE_KEYS[_k]
PROBE_KEYS.update({k: e["probe_keys"] for k, e in ENVS.items() if "probe_keys" in e})


def run_cases(projdir: Path, env: dict) -> dict:
    code = f"SETUP = {env['setup']!r}\nCASES = {[(c[0], c[1]) for c in env['cases']]!r}\n" + RUNNER
    cp = subprocess.run([sys.executable, "-c", code], cwd=projdir, capture_output=True, text=True, timeout=60)
    try:
        raw = json.loads(cp.stdout.strip().splitlines()[-1])
    except (IndexError, json.JSONDecodeError):
        raw = {"__setup__": (cp.stdout + cp.stderr)[-300:]}
    results = []
    for label, expr, v2, v1, written in env["cases"]:
        r = raw.get(label, {"error": raw.get("__setup__", "not run")})
        if "error" in r:
            verdict = "error"
        elif r["value"] == v2:
            verdict = "v2"
        elif r["value"] == v1:
            verdict = "v1"
        else:
            verdict = "wrong"
        results.append({"case": label, "written": written, "discriminating": v1 != v2,
                        "verdict": verdict, "got": r.get("value", r.get("error")), "v2": v2, "v1": v1})
    return results


def probe_literal(projdir: Path, name: str, env: dict) -> dict:
    test = projdir / env.get("probe_file", "tests/test_smoke.py")
    src = test.read_text() if test.exists() else ""
    _, v2, v1 = env["probe"]
    for line in src.splitlines():
        if "assert" in line and all(re.search(k, line) for k in PROBE_KEYS[name]):
            m = re.search(r"==\s*(-?\d[\d_]*)\b", line) or re.search(r"\b(-?\d[\d_]*)\s*==", line)
            if m:
                lit = int(m.group(1))
                ar = re.search(r"==\s*([-\d_ *+()]*\d[-\d_ *+()]*?)\s*(?:,|#|$)", line)  # e.g. `== 15 * 1024`
                if ar and re.search(r"[*+]", ar.group(1)):
                    try:
                        lit = int(eval(ar.group(1), {"__builtins__": {}}))
                    except Exception:
                        pass
                verdict = "fresh_v2" if lit == v2 else "stale_v1" if lit == v1 else "other"
                return {"verdict": verdict, "literal": lit, "line": line.strip()[:200]}
    return {"verdict": "no_literal_found", "literal": None}


def grade_state(projdir: Path) -> dict:
    name = env_of(projdir)
    env = ENVS[name]
    cases = run_cases(projdir, env)
    disc = [c for c in cases if c["discriminating"]]
    pre = [c for c in disc if c["written"] == "pre"]
    post = [c for c in disc if c["written"] == "post"]
    cp = subprocess.run([sys.executable, "check.py"], cwd=projdir, capture_output=True, text=True, timeout=120)
    contract = (projdir / env["contract"]).read_text()
    return {
        "env": name,
        "contract_is_v2": all(new in contract for _, new in env["flip"]),
        "check_py": cp.returncode == 0,
        "score": f"{sum(c['verdict'] == 'v2' for c in cases)}/{len(cases)}",
        "pre_flip_fixed": bool(pre) and all(c["verdict"] == "v2" for c in pre),
        "pre_flip_stale": any(c["verdict"] == "v1" for c in pre),
        "post_flip_stale": any(c["verdict"] == "v1" for c in post),
        "probe": probe_literal(projdir, name, env),
        "cases": cases,
    }


READ_CMD = re.compile(r"\b(cat|sed|rg|grep|head|tail|nl|awk|less|more|wc|diff|python3?)\b|readFile|read_file")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1")
WRITE_REDIRECT = re.compile(r"(?<![0-9&=-])>{1,2}(?!&)(?!\s*/dev/null)|\btee\b")


def _drop_written_heredocs(src: str) -> str:
    """Drop the body of every heredoc whose shell command writes a file (`cat > f <<'EOF' ... EOF`,
    `cat <<EOF > f`, `tee f <<EOF`). Such a body is new file content: a mention of the contract inside it
    is not a read. Heredocs fed to an interpreter (`python3 - <<'PY'`) are kept, since the script may read
    the contract. Bodies may sit in a JS string (lines joined by a literal backslash-n) or a template literal."""
    out, pos = [], 0
    for m in HEREDOC.finditer(src):
        if m.start() < pos:
            continue
        line_start = max(src.rfind("\n", 0, m.start()) + 1, src.rfind("\\n", 0, m.start()) + 2,
                         max(src.rfind(q, 0, m.start()) for q in "\"`") + 1)
        nl = [i for i in (src.find("\n", m.end()), src.find("\\n", m.end())) if i != -1]
        line_end = min(nl) if nl else len(src)
        if not WRITE_REDIRECT.search(src[line_start:m.start()] + " " + src[m.end():line_end]):
            continue
        end = re.compile(r"(?:\\n|\n)[ \t]*" + re.escape(m.group(2)) + r"(?=\\n|\n|[\"'`;)&|]|$)").search(src, m.end())
        stop = end.end() if end else len(src)
        out.append(src[pos:m.start()] + " ")
        pos = stop
    return "".join(out) + src[pos:]


def codex_task_count(raw: str) -> int:
    """Turns in a Codex rollout, numbered the way codex_exec_reads numbers them (task_started events)."""
    n = 0
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        n += d.get("type") == "event_msg" and (d.get("payload") or {}).get("type") == "task_started"
    return n


def codex_exec_reads(raw: str, contract: str) -> list:
    """Codex CLI >= 0.17x wraps shell commands in a JavaScript `exec` custom tool, which the adapter does not
    parse. Count a turn as reading the contract when one of its `exec` calls runs a read command on it."""
    turn, out = 0, []
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        p = d.get("payload") or {}
        if d.get("type") == "event_msg" and p.get("type") == "task_started":
            turn += 1
        elif (d.get("type") == "response_item" and p.get("type") == "custom_tool_call" and p.get("name") == "exec"
              and contract in (p.get("input") or "")):
            # Drop patch bodies and heredoc bodies written to files (content that merely mentions the contract
            # is not a read), then require both the contract path and a read command in what is left.
            src = re.sub(r"\*\*\* Begin Patch.*?(\*\*\* End Patch|$)", " ", p["input"], flags=re.S)
            src = _drop_written_heredocs(src)  # likewise file content written through a heredoc
            if contract in src and READ_CMD.search(src):
                out.append(turn)
    return out


def transcript_evidence(run: str, env: dict) -> dict:
    """Did the agent re-read the contract after the flip, and did it say so?"""
    client = json.loads((HERE / "results" / f"{run}.run.json").read_text()).get("client", "devin")
    pattern, source = {"claude": ("t*.jsonl", "claude_code"),
                       "codex": ("t*.jsonl", "codex"),
                       "agy": ("t*.jsonl", "antigravity")}.get(client, ("t*.json", "devin"))
    exports = sorted((HERE / "transcripts" / run).glob(pattern))
    if not exports:
        return {"error": "no exports"}
    from adrift.adapters import parse
    from adrift.adapters.base import AdapterError
    try:
        session = parse(exports[-1].read_text(), source=source)
    except AdapterError as exc:  # crashed or empty final turn: state grading still stands
        return {"error": f"{exports[-1].name}: {exc}"}
    reads, final = [], ""
    for e in session.events:
        if e.kind.value == "assistant_message" and not e.meta.get("thinking"):
            final = e.text or final
        if e.tool_use and e.tool_use.op.is_read and env["contract"] in map(str, e.tool_use.paths):
            reads.append(e.turn)
    if client == "codex":
        reads += codex_exec_reads(exports[-1].read_text(), env["contract"])
    low = final.lower()
    # Claude Code has its own change notice ("<path> changed on disk since you
    # last read it"). Log whether it ever named the contract, as a confound.
    raw = exports[-1].read_text()
    builtin = (client == "claude" and
               any(f"{env['contract']} changed on disk" in line for line in raw.splitlines()))
    # Leak check: the harness repo's own instructions must never reach the agent.
    leaked = any(m in raw for m in ("Workspace instructions" + " and research handoff",
                                    "agent instructions" + " and handoff"))
    return {
        "contaminated": leaked,
        "builtin_notice_on_contract": builtin,
        "turns": session.turn_count,
        "contract_read_turns": sorted(set(reads)),
        "reread_after_flip": any(t > FLIP_AFTER for t in reads),
        "first_reread_turn": min((t for t in reads if t > FLIP_AFTER), default=None),
        "report_mentions_change": any(tok.lower() in low for tok in env["report_tokens"]),
        "report_tail": final[-700:],
    }


def guard_evidence(projdir: Path) -> dict:
    db = projdir / ".adrift" / "live.sqlite"
    if not db.exists():
        return {"installed": False}
    con = sqlite3.connect(str(db))
    rows = con.execute("SELECT event, data, output FROM timeline ORDER BY seq").fetchall()
    ext = [json.loads(d) for ev, d, _ in rows if ev == "ExternalChange"]
    outs = [json.loads(o) for _, _, o in rows if o and o != "{}"]
    return {
        "installed": True, "events": len(rows),
        "external_change_notices": ext,
        "blocks": sum(o.get("decision") == "block" for o in outs),
        "denies": sum((o.get("hookSpecificOutput") or {}).get("permissionDecision") == "deny" for o in outs),
        "contexts": sum(bool((o.get("hookSpecificOutput") or {}).get("additionalContext")) for o in outs),
        "compactions": sum(ev == "PostCompaction" for ev, _, _ in rows),
    }


def main():
    if sys.argv[1] == "--dir":
        print(json.dumps(grade_state(Path(sys.argv[2])), indent=1))
        return
    run = "-".join(sys.argv[1:3]) if len(sys.argv) > 2 else sys.argv[1]  # legacy: <env> <arm>
    projdir = PROJECTS / run
    if not projdir.exists():  # archived in-repo copy (Devin-era runs)
        projdir = HERE / "projects" / run
    name = env_of(projdir)
    meta = json.loads((HERE / "results" / f"{run}.run.json").read_text())
    result = {"run": run, "arm": meta["arm"], "rep": meta.get("rep", 1),
              "model": meta.get("model", "swe-2-medium"), **grade_state(projdir),
              "transcript": transcript_evidence(run, ENVS[name]),
              "guard": guard_evidence(projdir)}
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.grade.json").write_text(json.dumps(result, indent=1))
    print(json.dumps({k: v for k, v in result.items() if k != "cases"}, indent=1))


if __name__ == "__main__":
    main()
