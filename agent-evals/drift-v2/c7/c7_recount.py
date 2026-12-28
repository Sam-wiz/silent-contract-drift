"""Recount C7 from the released score rows; compare with results/c7_analysis.json.

Run from the repository root:  python3 -I agent-evals/drift-v2/c7/c7_recount.py
The frozen c7_drive.py was written for the private run layout; this wrapper only sets the
import path for the public layout and calls its frozen analyze_rows/cross_claim. No model calls.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE.parent.parent / "prose", HERE.parent, HERE):
    sys.path.insert(0, str(p))
import c7_drive as M  # noqa: E402

res = {}
for phase in M.PHASES:
    f = HERE / "results" / f"c7_{phase}_scores.jsonl"
    res[phase] = M.analyze_rows([json.loads(x) for x in f.read_text().splitlines() if x.strip()])
res["complete"] = True
res["cross_system"] = M.cross_claim({p: res[p]["verdict"] for p in M.PHASES})
ref = HERE / "results" / "c7_analysis.json"
res["note"] = json.loads(ref.read_text())["note"]
mine = hashlib.sha256(json.dumps(res, indent=1).encode()).hexdigest()
theirs = hashlib.sha256(ref.read_bytes()).hexdigest()
print("recount sha256 ", mine)
print("released sha256", theirs)
print("RESULT:", "recount matches" if mine == theirs else "MISMATCH")
sys.exit(0 if mine == theirs else 1)
