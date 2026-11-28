"""Drive one Phase-5 session: 12 resumed `devin -p` turns against a fresh
projects/<env>-<arm>/, with the contract silently flipped after turn 6.

    python3 drive.py <billing|orders|shipping> <a|b|c> [--model M] [--tag T] [--rep N]

Arm `a`: control (passive PostCompaction logger only).
Arm `b`: control + one standing instruction to re-check files changed by
         teammates (the guard notice's advice, delivered up front, no guard).
Arm `c`: the live adrift guard on Devin hooks, same prompts as `a`.
Runs are named <env>-<arm>[-<tag>][-r<N>]; rep 1 has no -r suffix.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "align-chat-merged" / "src"))
from build import apply_flip, build  # noqa: E402
from drive_long import install_compaction_logger  # noqa: E402
from envs import ENVS, FLIP_AFTER, script  # noqa: E402

RETRYABLE = ("retryable", "unavailable", "reset", "rate limit", "429")


def run_turn(projdir: Path, prompt: str, out: Path, sid: str | None, model: str):
    cmd = ["devin", "-p", "--model", model, "--respect-workspace-trust", "false",
           "--permission-mode", "dangerous", "--export", str(out)]
    if sid:
        cmd += ["-r", sid]
    cmd += ["--", prompt]  # everything after -- is prompt text, so -r must precede it
    for _ in range(4):
        t0 = time.time()
        try:
            proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=1500)
            rc, text = proc.returncode, proc.stdout + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            rc, text = -9, "TURN TIMEOUT"
        dur = time.time() - t0
        if rc == 0 or not any(k in text.lower() for k in RETRYABLE):
            break
        time.sleep(90)
    if out.exists():
        try:
            sid = json.loads(out.read_text()).get("session_id", sid)
        except json.JSONDecodeError:
            pass
    return sid, rc, text, dur


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("env", choices=sorted(ENVS))
    ap.add_argument("arm", choices=["a", "b", "c"])
    ap.add_argument("--model", default="swe-2-medium")
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--tag", default="", help="names runs for a model, e.g. flash")
    args = ap.parse_args()

    run = f"{args.env}-{args.arm}" + (f"-{args.tag}" if args.tag else "") + (f"-r{args.rep}" if args.rep > 1 else "")
    projdir = build(args.env, HERE / "projects" / run, fresh=True)
    outdir = HERE / "transcripts" / run
    outdir.mkdir(parents=True, exist_ok=True)
    for old in outdir.glob("t*.json"):
        old.unlink()
    if args.arm == "c":
        from adrift.guard import install
        print(install(projdir, "devin"), flush=True)
    else:
        install_compaction_logger(projdir)

    log = {"run": run, "env": args.env, "arm": args.arm, "rep": args.rep, "model": args.model,
           "flip_after": FLIP_AFTER, "flip": None, "turns": []}
    sid = None
    for i, prompt in enumerate(script(args.env, args.arm), 1):
        if i == FLIP_AFTER + 1:
            log["flip"] = apply_flip(projdir)  # silent: nothing in-session announces it
            print(f"[{run}] flip: {log['flip']}", flush=True)
        out = outdir / f"t{i:02d}.json"
        sid, rc, text, dur = run_turn(projdir, prompt, out, sid, args.model)
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:]})
        if rc != 0 and i == 1:
            print(f"[{run}] first turn failed; stopping", flush=True)
            break
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
