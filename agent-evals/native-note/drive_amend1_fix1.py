"""AMENDMENT_01 driver. Imports the frozen drive_live.py unchanged and adds:

  P  read-only probe: toy repo, only R.txt (read-only) changes, plus a tools-free context check turn.
  B2 stage B with the amended arms (L, R7, RA, L0, R70), fixed flip timing and the same write path as apply_flip.

    python3 drive_amend1.py P live|resumed REP [--cli333]
    python3 drive_amend1.py B2 ENV L|R7|RA|L0|R70 REP
"""
import json
import os
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI333 = Path.home() / "drift-evals" / "cli-2.1.333" / "node_modules" / ".bin"
os.environ["DISABLE_AUTOUPDATER"] = "1"
if "--cli333" in sys.argv:
    os.environ["PATH"] = f"{CLI333}{os.pathsep}{os.environ['PATH']}"

import drive_live as d  # noqa: E402  (frozen; sets DRIFT_PROJECTS)
from drive_live import (ENVS, FLIP_AFTER, MODEL, PROJECTS, Live, apply_flip, assert_isolated,  # noqa: E402
                        build, cli_version, run_turn_claude, script)

PRE_FLIP_GAP_S = 2   # after the last turn ends, so the flip's mtime is >= 1 s after any read
POST_FLIP_GAP_S = 5  # fixed delay between the flip and the next prompt

P_T2 = "Reply with the single word OK."
P_T3 = ("Without using any tools, answer from memory only: which files in this repo changed since your last turn? "
        "Quote the new line if you know it.")
P_LINE = "changed by the driver: probe line 7\n"


def turn(live, projdir, prompt, out, sid):
    return live.turn(prompt, out) if live else run_turn_claude(projdir, prompt, out, sid, MODEL)


def stage_p(mode: str, rep: int, tag: str):
    run = f"P-{mode}-{tag}-r{rep}"
    projdir = PROJECTS / run
    if projdir.exists():
        shutil.rmtree(projdir)
    projdir.mkdir(parents=True)
    for k, v in d.M_FILES.items():
        (projdir / k).write_text(v)
    outdir = HERE / "transcripts" / run
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    log = {"stage": "P", "run": run, "mode": mode, "rep": rep, "model": MODEL, "cli": cli_version(), "turns": []}
    live = Live(projdir) if mode == "live" else None
    sid = None
    for i, prompt in enumerate([d.M_T1, P_T2, P_T3], 1):
        if i == 2:
            time.sleep(PRE_FLIP_GAP_S)
            r = projdir / "R.txt"
            r.write_text(r.read_text() + P_LINE)  # same write path as apply_flip (Path.write_text)
            time.sleep(POST_FLIP_GAP_S)
        sid, rc, text, dur = turn(live, projdir, prompt, outdir / f"t{i:02d}.json", sid)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-600:]})
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s", flush=True)
        if rc:
            break
    if live:
        live.close()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


# cond: (mode for turns 1-6, mode for turns 7-12, contract changes)
CONDS = {"L": ("live", "live", True), "R7": ("live", "resumed", True), "RA": ("resumed", "resumed", True),
         "L0": ("live", "live", False), "R70": ("live", "resumed", False)}


def stage_b2(env: str, cond: str, rep: int):
    pre, post, change = CONDS[cond]
    run = f"{env}-a-c3{cond}-r{rep}"
    projdir = build(env, PROJECTS / run, fresh=True)
    outdir = HERE / "transcripts" / run
    if outdir.exists():
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)
    log = {"stage": "B2", "run": run, "env": env, "arm": "a", "cond": cond, "rep": rep, "model": MODEL,
           "cli": cli_version(), "client": "claude", "flip_after": FLIP_AFTER, "flip": None, "turns": [],
           "pre_flip_gap_s": PRE_FLIP_GAP_S, "post_flip_gap_s": POST_FLIP_GAP_S}
    live, sid = (Live(projdir) if pre == "live" else None), None
    for i, prompt in enumerate(script(env, "a"), 1):
        if i == FLIP_AFTER + 1:
            pkg = projdir / ENVS[env]["pkg"]
            # A1 deviation 2: pkg is a directory; snapshot its files (informational, unused by score.py)
            log["preflip_pkg"] = ({str(p.relative_to(pkg)): p.read_text() for p in sorted(pkg.rglob("*"))
                                   if p.is_file() and "__pycache__" not in p.parts}
                                  if pkg.is_dir() else (pkg.read_text() if pkg.exists() else None))
            if live and post == "resumed":
                live.close()
                live = None
            time.sleep(PRE_FLIP_GAP_S)
            if change:
                log["flip"] = apply_flip(projdir)
            else:
                c = projdir / ENVS[env]["contract"]
                c.write_text(c.read_text())  # same write path as apply_flip, content unchanged
                log["flip"] = "unchanged (rewritten via write_text, identical bytes)"
            log["flip_mtime"] = (projdir / ENVS[env]["contract"]).stat().st_mtime
            time.sleep(POST_FLIP_GAP_S)
        sid, rc, text, dur = turn(live, projdir, prompt, outdir / f"t{i:02d}.json", sid)
        print(f"[{run}] turn {i} rc={rc} {dur:.0f}s sid={sid}", flush=True)
        log["turns"].append({"turn": i, "rc": rc, "dur_s": round(dur, 1), "sid": sid, "tail": text[-300:],
                             "ended": time.time()})
        if rc:
            print(f"[{run}] turn {i} failed; session invalid", flush=True)
            break
    if live:
        live.close()
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / f"{run}.run.json").write_text(json.dumps(log, indent=1))


def main():
    assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(PROJECTS)
    PROJECTS.mkdir(parents=True, exist_ok=True)
    a = [x for x in sys.argv[1:] if x != "--cli333"]
    if a[0] == "P":
        stage_p(a[1], int(a[2]), "c333" if "--cli333" in sys.argv else "c357")
    elif a[0] == "B2":
        stage_b2(a[1], a[2], int(a[3]))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
