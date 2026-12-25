"""AMENDMENT_01: append one §4 judgment to scan_log_am01.jsonl.
Usage: oss_log_am01.py idx include|exclude reason [D_path D_lines D_quote]
include -> counted, unless repo already has 3 counted (then error) or the D cluster already has 2 (logged pass4-dcap)."""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from oss_view_am01 import rr, ROOT
LOG = ROOT/"scan_log_am01.jsonl"
def recs(): return [json.loads(l) for l in open(LOG)] if LOG.exists() else []
def overlap(a, b):
    sp = lambda x: (lambda t: (int(t[0]), int(t[-1])))(str(x).split("-")); (a0, a1), (b0, b1) = sp(a), sp(b); return a0 <= b1 and b0 <= a1
if __name__ == "__main__":
    idx = int(sys.argv[1]); c = rr()[idx]; R = recs()
    assert idx not in {r["idx"] for r in R}, f"idx {idx} already logged"
    dec = sys.argv[2]; assert dec in ("include", "exclude")
    rec = {"idx": idx, "repo": c["repo"], "sha": c["sha"], "parent": c["parent"], "issue": c["issue_number"], "issue_via": c["issue_via"],
           "decision": dec, "reason": sys.argv[3], "logged": datetime.datetime.now().isoformat(timespec="seconds")}
    if dec == "include":
        rec.update(D_path=sys.argv[4], D_lines=sys.argv[5], D_quote=sys.argv[6])
        counted = [r for r in R if r["decision"] == "include"]
        assert sum(r["repo"] == c["repo"] for r in counted) < 3, "repo already has 3 counted tasks"
        same = [r for r in counted if r["repo"] == c["repo"] and r["D_path"] == rec["D_path"] and overlap(r["D_lines"], rec["D_lines"])]
        if len(same) >= 2: rec["decision"] = "pass4-dcap"
        rec["D_cluster"] = same[0]["D_cluster"] if same else f"{c['repo']}:{rec['D_path']}:{rec['D_lines']}"
    open(LOG, "a").write(json.dumps(rec) + "\n"); print("logged", idx, rec["repo"], rec["decision"], rec.get("D_cluster", ""))
