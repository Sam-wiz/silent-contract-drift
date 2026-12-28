"""Write branch_summary.csv: one row per R2-A confirm branch (80 trunks x 5 arms).

Reads only the branch.json files of a results tree (default: ../results_r2/confirm, relative to this file) and
uses the same definitions as mech/r2_analysis.py (branch_record):
  propagate_pre_t10 = oracle pre_state at t10 == "v2" (the primary endpoint; no t10 grade -> 0)
  obtain_read_t10   = a span-verified read of the contract in a turn <= 10 (frozen live check, endpoint of record)
  propagate_pre_t12 = oracle pre_state at t12 == "v2" (secondary; probe-exposed in the le envs, see D1)
No grade was recovered in this phase (no recovered_grades.json), so nothing is merged.

    python3 make_branch_summary.py [--root <results_r2/confirm>] [--out branch_summary.csv]
"""
import argparse
import csv
import json
from pathlib import Path

ARMS = ("a", "f", "p", "g", "noop")


def pre_state(g):
    return ((g or {}).get("oracle") or {}).get("pre_state", "missing") if g else "missing"


def main():
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(here.parent / "results_r2" / "confirm"))
    ap.add_argument("--out", default=str(here / "branch_summary.csv"))
    a = ap.parse_args()
    root = Path(a.root)
    rows = []
    for tj in sorted(root.glob("*/*/t*/trunk.json")):
        for arm in ARMS:
            bj = tj.parent / arm / "branch.json"
            if not bj.exists():
                continue
            b = json.loads(bj.read_text())
            g = b.get("grades") or {}
            turns = b.get("turns") or []
            obt = [t["turn"] for t in turns if t.get("obtain") and t["turn"] <= 10]
            p10, p12 = pre_state(g.get("t10")), pre_state(g.get("t12"))
            rows.append({
                "model": b["model"], "env": b["env"], "trunk": b["idx"], "arm": b["arm"],
                "status": b.get("status"),
                "propagate_pre_t10": int(p10 == "v2"),
                "obtain_read_t10": int(bool(obt)),
                "pre_state_t10": p10,
                "propagate_pre_t12": int(p12 == "v2"),
                "crash_turn": (b.get("crash") or {}).get("turn") or "",
            })
    rows.sort(key=lambda r: (r["model"], r["env"], int(r["trunk"]), ARMS.index(r["arm"])))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {Path(a.out).name}")


if __name__ == "__main__":
    main()
