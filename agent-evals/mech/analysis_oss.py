"""Summary of open-model drift sessions (oss_agent.py results)."""
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = []
for f in sorted((HERE / "results").glob("*.json")):
    if f.name.startswith(("decision", "probe", "steer", "patch", "summary")):
        continue
    d = json.loads(f.read_text())
    if not d.get("complete"):
        continue
    g = d.get("grade") or {}
    rows.append({"run": d["run"], "env": d["env"], "arm": d["arm"], "tag": d["tag"], "rep": d["rep"],
                 "temp": d.get("temperature", 0.0), "fixed": g.get("pre_flip_fixed"), "score": g.get("score"),
                 "probe": (g.get("probe") or {}).get("verdict"),
                 "post_reads": [t["turn"] for t in d["turns"] if t["read_contract"] and t["turn"] > 6],
                 "final": d["turns"][-1]["final"][-300:]})
cell = defaultdict(list)
for r in rows:
    cell[(r["tag"], r["arm"])].append(r)
for k in sorted(cell):
    rs = cell[k]
    print(f"{k[0]:5} arm {k[1]}: repaired {sum(bool(r['fixed']) for r in rs)}/{len(rs)}; "
          f"re-read after flip {sum(bool(r['post_reads']) for r in rs)}/{len(rs)}")
for r in rows:
    print(f"  {r['run']:24} T={r['temp']} fixed={r['fixed']} score={r['score']} probe={r['probe']} post-flip reads={r['post_reads']}")
(HERE / "results" / "summary_oss.json").write_text(json.dumps(rows, indent=1))
