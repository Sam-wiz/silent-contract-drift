"""C2 feasibility session (protocol §2.5; ilya go 2026-12-24). One billing prefix on Sonnet, arm g
(guard text at turn 7), then a fork with headless /compact and one continuation turn.
UNSCORED: code outcomes are not read or graded; excluded from every analysis.
Checks only: does /compact run headless after --resume --fork-session, is the summary recorded,
does the compacted fork accept a further turn, and is the parent session left intact."""
import json, os, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
from build import PROJECTS, apply_flip, assert_isolated, build  # noqa: E402
from drive import run_turn_claude  # noqa: E402
from envs import FLIP_AFTER, script  # noqa: E402

ENV, ARM, MODEL = "billing", "g", "sonnet"
RUN = "billing-c2feas-g-sonnet"  # prose/build.env_of needs the env name as prefix
OUT = HERE / "feasibility" / "attempt2"


def compact_fork(projdir, sid):
    # /compact is a built-in slash command, so this one call omits --disable-slash-commands.
    cmd = ["claude", "-p", "--model", MODEL, "--output-format", "json", "--permission-mode", "acceptEdits",
           "--setting-sources", "project", "--strict-mcp-config", "--resume", sid, "--fork-session", "--", "/compact"]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    try:
        res = json.loads(p.stdout)
    except json.JSONDecodeError:
        res = {}
    return {"rc": p.returncode, "dur_s": round(time.time() - t0, 1), "session_id": res.get("session_id"),
            "is_error": res.get("is_error"), "result": (res.get("result") or "")[:400], "stderr": p.stderr[-600:]}


def transcript(sid):
    hits = sorted((Path.home() / ".claude" / "projects").glob(f"*/{sid}.jsonl")) if sid else []
    return hits[-1] if hits else None


def main():
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    OUT.mkdir(parents=True, exist_ok=True)
    projdir = build(ENV, PROJECTS / RUN, fresh=True)
    turns = script(ENV, ARM)
    log = {"run": RUN, "label": "feasibility, unscored, excluded from all analyses", "claude_version":
           subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.strip(), "turns": []}
    sid = None
    for i in range(1, FLIP_AFTER + 2):  # turns 1..7
        if i == FLIP_AFTER + 1:
            log["flip"] = apply_flip(projdir)
        sid, rc, _text, dur = run_turn_claude(projdir, turns[i - 1], OUT / f"t{i:02d}.json", sid, MODEL)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid})
        print(f"turn {i} rc={rc} {dur:.0f}s", flush=True)
        if rc != 0:
            break
    parent_before = transcript(sid).stat().st_size if transcript(sid) else None
    c = compact_fork(projdir, sid)
    log["compact"] = c
    print("compact:", {k: c[k] for k in ("rc", "dur_s", "session_id", "is_error")}, flush=True)
    fsid = c["session_id"]
    tp = transcript(fsid)
    if tp:
        lines = [json.loads(l) for l in tp.read_text().splitlines() if l.strip()]
        log["fork_transcript"] = {"lines": len(lines),
                                  "compact_boundary": sum(1 for d in lines if d.get("subtype") == "compact_boundary"),
                                  "compact_summary": sum(1 for d in lines if d.get("isCompactSummary"))}
        (OUT / "compact.jsonl").write_bytes(tp.read_bytes())
    log["parent_intact"] = (transcript(sid).stat().st_size == parent_before) if parent_before else None
    log["parent_sid"], log["fork_sid"] = sid, fsid
    if fsid and fsid != sid:
        s2, rc, _t, dur = run_turn_claude(projdir, turns[FLIP_AFTER + 1], OUT / "t08-compacted.json", fsid, MODEL)
        log["post_compact_turn"] = {"rc": rc, "dur_s": round(dur, 1), "sid": s2}
        print(f"post-compact turn rc={rc}", flush=True)
    (OUT / "run.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
