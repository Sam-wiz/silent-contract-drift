"""Recover t10/t12 grades lost to a kill between the end-of-turn save and the grade (validator report E, S2;
R2_DEVIATIONS.md). Outcome-blind: it prints counts only, never a grade.

r2.py saves the turn and the per-turn tree snapshot (<R2_STATE>/<phase>/<branch>/tNN) BEFORE it grades t10 / t12.
A kill in between leaves a branch with the turn recorded but no grade, and on resume r2.py never grades it. This
script finds every branch with len(turns) >= 4 and no t10 grade (or len(turns) >= 6 and no t12 grade), grades the
saved snapshot with the frozen prose/grade_r2.grade_tree, and writes the result to
results_r2/<phase>/recovered_grades.json (branch.json files are never modified). r2_analysis.py merges these
grades only where branch.json has none.

The snapshot is copied to a temporary directory with the branch's working-directory name before grading, so the
grader sees the same tree, under the same folder name, that the live grade would have seen.

    python3 r2_recover_grades.py --phase confirm [--root results_r2] [--state ~/drift-evals/r2-state] [--dry-run]

Refuses to run while any r2.py / r2_confirm.py process is alive (a live branch may be about to grade), unless
--force.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
RES = HERE / "results_r2"
FLIP_AFTER = 6
NEED = {"t10": 10 - FLIP_AFTER, "t12": 12 - FLIP_AFTER}  # turns recorded (t07..) for the checkpoint to exist


def live_processes() -> list:
    cp = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True)
    me = os.getpid()
    out = []
    for line in cp.stdout.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if int(pid) == me:
            continue
        if any(k in cmd for k in ("r2.py trunk", "r2.py fork", "r2.py branch", "r2_confirm.py")) and "grep" not in cmd:
            out.append(line.strip())
    return out


def default_state() -> Path:
    proj = Path(os.environ.get("R2_PROJECTS", Path.home() / "drift-evals" / "r2"))
    return proj.parent / "r2-state"


def find_missing(root: Path, phase: str, recovered: dict) -> list:
    """[(key, branch_json_path, branch, checkpoint)] for every checkpoint that is recorded but ungraded."""
    out = []
    base = root / phase
    for bj in sorted(base.glob("*/*/t*/*/branch.json")):
        b = json.loads(bj.read_text())
        key = bj.parent.relative_to(base).as_posix()
        n = len(b.get("turns") or [])
        for t, need in NEED.items():
            if n >= need and t not in (b.get("grades") or {}) and t not in recovered.get(key, {}):
                out.append((key, bj, b, t))
    return out


def grade_snapshot(snap: Path, workname: str, env: str) -> dict:
    from grade_r2 import grade_tree
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp) / workname
        shutil.copytree(snap, w, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc"))
        return grade_tree(w, env)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="confirm")
    ap.add_argument("--root", default=str(RES))
    ap.add_argument("--state", default=None, help="R2_STATE (default: $R2_PROJECTS/../r2-state)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="skip the live-process check")
    a = ap.parse_args(argv)
    if not a.force:
        lp = live_processes()
        if lp:
            raise SystemExit("refusing: R2 processes are still running:\n  " + "\n  ".join(lp[:10]))
    root, state = Path(a.root), Path(a.state) if a.state else default_state()
    outp = root / a.phase / "recovered_grades.json"
    recovered = json.loads(outp.read_text()) if outp.exists() else {}
    todo = find_missing(root, a.phase, recovered)
    n_ok, n_nosnap, log = 0, 0, []
    for key, bj, b, t in todo:
        model_tag = key.split("/")[0]
        name = f"{b['env']}-{model_tag}-{a.phase}-t{b['idx']}-{b['arm']}"
        snap = state / a.phase / name / f"t{int(t[1:]):02d}"
        if not snap.is_dir():
            n_nosnap += 1
            log.append({"branch": key, "checkpoint": t, "result": "no snapshot", "snapshot": str(snap)})
            continue
        if a.dry_run:
            log.append({"branch": key, "checkpoint": t, "result": "would grade", "snapshot": str(snap)})
            continue
        g = grade_snapshot(snap, name, b["env"])
        g["recovered"] = {"from_snapshot": str(snap), "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                          "branch_status": b.get("status"), "n_turns": len(b.get("turns") or [])}
        recovered.setdefault(key, {})[t] = g
        n_ok += 1
        log.append({"branch": key, "checkpoint": t, "result": "graded"})  # no outcome is printed
    if not a.dry_run and n_ok:
        outp.write_text(json.dumps(recovered, indent=1))
    logp = root / a.phase / "recovered_grades.log.jsonl"
    if not a.dry_run and log:
        with logp.open("a") as f:
            for rec in log:
                f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M:%S"), **rec}) + "\n")
    summary = {"ungraded_checkpoints_found": len(todo), "graded_now": n_ok, "no_snapshot": n_nosnap,
               "dry_run": a.dry_run, "file": str(outp)}
    for rec in log:
        print(f"  {rec['branch']} {rec['checkpoint']}: {rec['result']}")
    print(json.dumps(summary))
    return summary


if __name__ == "__main__":
    main()
