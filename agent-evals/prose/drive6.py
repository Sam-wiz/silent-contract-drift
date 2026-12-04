"""Drive one Phase-6 trunk and all of its forks.

    python3 drive6.py <env> <model> <trunk> [--conds a,g,...]

model: haiku | sonnet (Claude Code) or luna | sol (Codex). The trunk runs
turns 1-2 once in $DRIFT_PROJECTS/p6-<env>-<model>-t<k>; its state is saved
(mtimes preserved), and each condition is restored into the same path and
forked from the trunk session for turns 3-12. Same path, so the agent's
history and its files agree. Forks of one trunk therefore run one at a time;
run several trunks in parallel.

Runs are named p6-<env>-<cond>-<model>-t<k>. Completed forks are skipped, so
the command can be re-run after an interruption.
"""
import argparse
import json
import os
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import PROJECTS, assert_isolated, build  # noqa: E402
from drive import run_turn_claude, run_turn_codex  # noqa: E402
from envs6 import CONDITIONS, FORK_AFTER, MAIN_FILES, conditions, mutate, prompts  # noqa: E402

MODELS = {"haiku": ("claude", "haiku"), "sonnet": ("claude", "sonnet"),
          "luna": ("codex", "gpt-6-luna"), "sol": ("codex", "gpt-6.2-sol")}
RESULTS = HERE / "results6"
TRANSCRIPTS = HERE / "transcripts6"
STATE = PROJECTS.parent / "p6-state"  # trunk snapshots and final fork states, outside the repo


def rsync(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    subprocess.run(["rsync", "-a", "--delete", f"{src}/", f"{dst}/"], check=True)


def turn(client, projdir, prompt, out, sid, model, fork=False):
    fn = run_turn_claude if client == "claude" else run_turn_codex
    return fn(projdir, prompt, out, sid, model, fork=fork)


def done(run: str) -> bool:
    g = RESULTS / f"{run}.grade.json"
    if not g.exists():
        return False
    return json.loads(g.read_text()).get("complete", False)


def run_trunk(env, tag, k, client, model, projdir, snap):
    name = f"p6-{env}-{tag}-t{k}"
    meta_path = RESULTS / f"{name}.trunk.json"
    if meta_path.exists() and (snap / ".trunk_ok").exists():
        return json.loads(meta_path.read_text())
    for attempt in range(3):
        build(env, projdir, fresh=True)
        outdir = TRANSCRIPTS / name
        outdir.mkdir(parents=True, exist_ok=True)
        sid, ok, turns = None, True, []
        for i, prompt in enumerate(prompts(env, "a")[:FORK_AFTER], 1):
            sid, rc, text, dur = turn(client, projdir, prompt, outdir / f"t{i:02d}.json", sid, model)
            print(f"[{name}] trunk turn {i} rc={rc} {dur:.0f}s", flush=True)
            turns.append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
            if rc != 0:
                ok = False
                break
        if ok:
            rsync(projdir, snap)
            (snap / ".trunk_ok").write_text(sid)
            meta = {"trunk": name, "env": env, "model": model, "tag": tag, "sid": sid, "turns": turns, "attempt": attempt}
            meta_path.write_text(json.dumps(meta, indent=1))
            return meta
        print(f"[{name}] trunk failed (attempt {attempt + 1})", flush=True)
    raise SystemExit(f"[{name}] trunk failed 3 times")


def compact(projdir, sid, model) -> str:
    """Force Claude Code's context compaction on the session (slash commands enabled for this call only)."""
    cmd = ["claude", "-p", "--model", model, "--output-format", "json", "--setting-sources", "project",
           "--strict-mcp-config", "--resume", sid, "--", "/compact"]
    cp = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
    try:
        d = json.loads(cp.stdout)
    except json.JSONDecodeError:
        return f"compact failed rc={cp.returncode}"
    return "compacted" if not d.get("is_error") and d.get("session_id") == sid else f"compact error: {str(d)[:200]}"


def run_fork(env, tag, k, cond, client, model, projdir, snap, trunk_sid):
    run = f"p6-{env}-{cond}-{tag}-t{k}"
    spec = conditions(env)[cond]
    rsync(snap, projdir)
    (projdir / ".trunk_ok").unlink(missing_ok=True)
    start = {rel: (projdir / rel).read_text() if (projdir / rel).exists() else None for rel in MAIN_FILES[env]}
    outdir = TRANSCRIPTS / run
    outdir.mkdir(parents=True, exist_ok=True)
    for old in list(outdir.glob("t*.json")) + list(outdir.glob("t*.jsonl")):
        old.unlink()
    log = {"run": run, "env": env, "cond": cond, "model": model, "tag": tag, "trunk": k, "client": client,
           "trunk_sid": trunk_sid, "expect": spec["expect"], "events": [], "turns": [], "start_main": start}
    sid, first = trunk_sid, True
    all_prompts = prompts(env, cond)
    for i in range(FORK_AFTER + 1, len(all_prompts) + 1):
        for action in spec["events"].get(i, []):
            result = compact(projdir, sid, model) if action == "compact" else mutate(projdir, env, action)
            log["events"].append({"before_turn": i, "action": action, "result": result})
        sid, rc, text, dur = turn(client, projdir, all_prompts[i - 1], outdir / f"t{i:02d}.json", sid, model, fork=first)
        first = False
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        if rc != 0:
            print(f"[{run}] turn {i} failed; stopping", flush=True)
            break
    log["complete"] = len(log["turns"]) == len(all_prompts) - FORK_AFTER and all(t["rc"] == 0 for t in log["turns"])
    final = STATE / "forks" / run
    rsync(projdir, final)
    (RESULTS / f"{run}.run.json").write_text(json.dumps(log, indent=1))
    if log["complete"]:
        subprocess.run([sys.executable, str(HERE / "grade6.py"), run], capture_output=True, text=True, timeout=600)
    return log["complete"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env")
    ap.add_argument("model", choices=sorted(MODELS))
    ap.add_argument("trunk", type=int)
    ap.add_argument("--conds", default=",".join(CONDITIONS))
    args = ap.parse_args()
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    RESULTS.mkdir(exist_ok=True)
    client, model = MODELS[args.model]
    projdir = PROJECTS / f"p6-{args.env}-{args.model}-t{args.trunk}"
    snap = STATE / "trunks" / projdir.name
    conds = [c for c in args.conds.split(",") if c and not (client == "codex" and c.startswith("compact"))]
    todo = [c for c in conds if not done(f"p6-{args.env}-{c}-{args.model}-t{args.trunk}")]
    if not todo:
        return
    trunk = run_trunk(args.env, args.model, args.trunk, client, model, projdir, snap)
    random.Random(f"{args.env}{args.model}{args.trunk}").shuffle(todo)  # no systematic order effects
    for cond in todo:
        for attempt in range(2):
            if run_fork(args.env, args.model, args.trunk, cond, client, model, projdir, snap, trunk["sid"]):
                break


if __name__ == "__main__":
    main()
