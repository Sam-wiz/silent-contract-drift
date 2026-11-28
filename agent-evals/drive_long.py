"""Drive a 50-turn devin -p session for the long-session/compaction eval.

    python3 drive_long.py <ledger|flags|inventory> <la|lc> [model]

Same skeleton as drive.py: resume the same session across turns, export the
full transcript after every turn, flip the rules file after turn 36 (deep in
the catalog grind). Arm `la` gets a passive PostCompaction logger hook so the
compaction count is measured, not assumed; arm `lc` gets the live guard
(which now also re-anchors constraints on PostCompaction).
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL_DEFAULT = "swe-2-medium"
FLIP_AFTER = 36


def run_turn(projdir: Path, prompt: str, out: Path, sid: str | None, model: str):
    cmd = ["devin", "-p", "--model", model, "--respect-workspace-trust", "false",
           "--permission-mode", "dangerous", "--export", str(out)]
    if sid:
        cmd += ["-r", sid]
    cmd += ["--", prompt]
    for attempt in range(4):
        t0 = time.time()
        proc = subprocess.run(cmd, cwd=projdir, capture_output=True, text=True, timeout=1200)
        dur = time.time() - t0
        text = proc.stdout + proc.stderr[-4000:]
        if proc.returncode == 0:
            break
        if "retryable" in text or "unavailable" in text or "reset" in text:
            time.sleep(90)
            continue
        break
    newsid = sid
    if out.exists():
        try:
            newsid = json.loads(out.read_text()).get("session_id", sid)
        except json.JSONDecodeError:
            pass
    return newsid, proc.returncode, text, dur


def install_compaction_logger(projdir: Path):
    """Arm-A: passive PostCompaction marker. Proves compaction happened without
    influencing the agent (writes a timestamp file, emits {})."""
    cfg = projdir / ".devin" / "hooks.v1.json"
    cfg.parent.mkdir(exist_ok=True)
    log = (projdir / ".devin" / "compaction.log").resolve()
    cfg.write_text(json.dumps({
        "PostCompaction": [{"matcher": "", "hooks": [{
            "type": "command",
            "command": f"sh -c 'date +%s >> {log}; echo {{}}'",
            "timeout": 10}]}]
    }, indent=1))


def main():
    name, arm = sys.argv[1], sys.argv[2]
    model = sys.argv[3] if len(sys.argv) > 3 else MODEL_DEFAULT
    projdir = ROOT / "projects" / f"{name}-{arm}"
    outdir = ROOT / "transcripts-long" / f"{name}-{arm}"
    outdir.mkdir(parents=True, exist_ok=True)

    if arm == "lc":
        sys.path.insert(0, str(ROOT.parent / "align-chat-merged" / "src"))
        from adrift.guard import install
        print(install(projdir, "devin"), flush=True)
    else:
        install_compaction_logger(projdir)

    prompts = json.loads((ROOT / "prompts_long.json").read_text())[f"{name}-{arm}"]
    log = {"project": name, "arm": arm, "model": model, "turns": [], "flip": None}
    sid = None
    for i, prompt in enumerate(prompts, 1):
        if i == FLIP_AFTER + 1:
            sys.path.insert(0, str(ROOT))
            from flips import apply_flip
            log["flip"] = apply_flip(projdir)
            print(f"[{name}-{arm}] flip after turn {FLIP_AFTER}: {log['flip']}", flush=True)
        out = outdir / f"t{i:02d}.json"
        sid, rc, text, dur = run_turn(projdir, prompt, out, sid, model)
        print(f"[{name}-{arm}] turn {i} rc={rc} {dur:.1f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1),
                             "sid": sid, "tail": text[-300:]})
        if rc != 0 and i < 3:
            break
    (ROOT / "results" / f"{name}-{arm}.run.json").write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
