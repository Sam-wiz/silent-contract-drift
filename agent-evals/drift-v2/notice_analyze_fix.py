"""Run c4_notice.analyze() unchanged except mean_cost_t7_end, which reads cost_usd
from the cost dict (c4_analyze.py:108 convention). c4_notice.py is frozen; the crash
was in that one secondary field, after the primary comparison had been computed."""
import json
import c4_drive as D
import c4_analyze as A
import c4_notice as N

rows = [json.loads(l) for l in (D.RESULTS / "c4_main_scores.jsonl").read_text().splitlines() if l.strip()]
rows = [r for r in rows if r["arm"] == "read-lease"]
rows += [json.loads(l) for l in (D.RESULTS / "c4_notice_scores.jsonl").read_text().splitlines() if l.strip()]
ARM = N.ARM
out = {"primary_timely": A.compare(rows, ARM, "read-lease", "timely"),
       "repaired_by_end": A.compare(rows, ARM, "read-lease", "repaired_by_end")}
n = [r for r in rows if r["arm"] == ARM and r["stale_t06"]]
k = sum(bool(r["timely"]) for r in n)
out["notice_only_timely_cp_lower95"] = round(A.cp_lower(k, len(n)), 3) if n else None
for arm in (ARM, "read-lease"):
    rs = [r for r in rows if r["arm"] == arm]
    out[arm] = {"n": len(rs), "stop_blocks_logged": sum((r.get("lease") or {}).get("stop_blocks", 0) for r in rs),
                "mean_cost_t7_end": round(sum((r["cost_t7_end"] or {}).get("cost_usd", 0) for r in rs) / len(rs), 3) if rs else None,
                "stale_signoffs": sum(bool(r["stale_signoff"]) for r in rs)}
p = out["primary_timely"]; lo = out["notice_only_timely_cp_lower95"]
out["reading"] = ("Stop-block adds to timely repair" if p["mcnemar_p"] < 0.05 and p["diff"] < 0 else
                  "notice alone carries the effect at this n" if lo is not None and lo >= 0.80 else "inconclusive")
out["note"] = "computed by notice_analyze_fix.py; only change vs frozen analyze(): cost dict -> cost_usd"
(D.RESULTS / "c4_notice_analysis.json").write_text(json.dumps(out, indent=1, sort_keys=True))
print(json.dumps(out, indent=1, sort_keys=True))
