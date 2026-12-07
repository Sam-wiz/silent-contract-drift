"""Check scan.py's predictions against the observed canary matrix (results/canary.json)."""
import json
from pathlib import Path
import scan

ROOT = Path.home() / "drift-evals" / "canary"
CFG = {"claude": "setting-sources=project", "codex": "ignore-user-config", "agy": "default", "devin": "default"}
rows = json.loads((Path(__file__).parent / "results" / "canary.json").read_text())
bad = 0
for r in rows:
    if CFG.get(r["client"]) != r["config"] or r["rc"] != 0:
        continue
    work = ROOT / r["tree"] / "L0/L1/work"
    fn = (lambda w: scan.claude(w, local=False)) if r["client"] == "claude" else scan.CLIENTS[r["client"]]
    pred = set()
    for p in fn(work):
        rel = p.relative_to(ROOT / r["tree"])
        level = {"L0": "L0", "L0/L1": "L1", "L0/L1/work": "work"}[str(rel.parent)]
        pred.add((level, rel.name))
    obs = {tuple(x) for x in r["loaded"]}
    ok = pred == obs
    bad += not ok
    print(f"{'OK  ' if ok else 'FAIL'} {r['client']:6} {r['tree']:16}" + ("" if ok else f" pred-obs={pred - obs} obs-pred={obs - pred}"))
print("mismatches:", bad)
