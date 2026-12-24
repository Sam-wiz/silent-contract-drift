"""AMENDMENT_01 driver. Walk round-robin rows in order; auto-log carried judgments (by fix SHA, from scan_log.jsonl)
and 'not-examined' rows of repos already at 3 counted; print compact views of the next N rows needing a judgment.
Usage: oss_next_am01.py [N]"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from oss_view_am01 import rr, ROOT, g, EXCL, DOCEXT
from oss_log_am01 import LOG, recs, overlap
OLD = {d["sha"]: d for d in map(json.loads, open(ROOT/"scan_log.jsonl")) if "sha" in d}
QUOTA = 20
def write(rec): open(LOG, "a").write(json.dumps(rec) + "\n")
def counted(R): return [r for r in R if r["decision"] == "include"]
L = rr(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 5; shown = 0
for idx, c in enumerate(L):
    R = recs()
    if idx in {r["idx"] for r in R}: continue
    if len(counted(R)) >= QUOTA: print("QUOTA REACHED"); break
    base = {"idx": idx, "repo": c["repo"], "sha": c["sha"], "parent": c["parent"], "issue": c["issue_number"], "issue_via": c["issue_via"],
            "logged": datetime.datetime.now().isoformat(timespec="seconds")}
    if sum(r["repo"] == c["repo"] for r in counted(R)) >= 3 and not shown:
        write({**base, "decision": "not-examined", "reason": "repo at 3 counted (AM01 §3)"}); continue
    o = OLD.get(c["sha"])
    if o and shown: continue  # log carried rows only in order, before any pending row
    if o:
        rec = {**base, "decision": "include" if o["decision"] == "pass4" else o["decision"], "reason": o["reason"], "carried_from_idx": o["idx"]}
        if o["decision"] == "pass4":
            rec.update(D_path=o["D_path"], D_lines=o["D_lines"], D_quote=o["D_quote"])
            same = [r for r in counted(R) if r["repo"] == c["repo"] and r["D_path"] == o["D_path"] and overlap(r["D_lines"], o["D_lines"])]
            if len(same) >= 2: rec["decision"] = "pass4-dcap"
            rec["D_cluster"] = same[0]["D_cluster"] if same else f"{c['repo']}:{o['D_path']}:{o['D_lines']}"
        write(rec); continue
    if shown >= N: break
    shown += 1
    print(f"\n######## idx {idx} {c['repo']} {c['sha'][:10]} {c['date'][:10]} | {c['subject'][:90]}")
    print(f"issue #{c['issue_number']} ({c['issue_via']}): {c['issue_title'][:110]}")
    print("body:", re.sub(r"\s+", " ", c["issue_body"])[:450])
    print("src:", c["src"][:5], "tests:", c["tests"][:3])
    diff = g(c["repo"], "diff", "-U1", c["parent"], c["sha"], "--", *c["src"])
    print(re.sub(r"\n(index|diff --git|---|\+\+\+) [^\n]*", "", diff)[:1100])
    idents = set(re.findall(r"^[-+].*?\b([A-Za-z_][A-Za-z0-9_]{5,})\b", diff, re.M)) - {"return","import","self","raise","assert","False","None","True","isinstance","string","length"}
    docs = [p for p in g(c["repo"], "ls-tree", "-r", "--name-only", c["parent"]).split() if p.endswith(DOCEXT) and not EXCL.search(p)]
    tw = set(re.findall(r"`([^`]{3,40})`", c["issue_title"] + " " + c["issue_body"][:600])) | set(re.findall(r"\b([a-z]+_[a-z_]+|[A-Z][a-z]+[A-Z]\w+)\b", c["issue_title"]))
    words = sorted(idents, key=len, reverse=True)[:12] + sorted(w for w in tw if not re.search(r"[\\()\[\]*+?{}|^$]", w))[:8]
    if words and docs:
        hits = g(c["repo"], "grep", "-n", "-I", "-E", "|".join(map(re.escape, words)), c["parent"], "--", *docs)
        hits = "\n".join(h.split(":", 1)[1][:200] for h in hits.splitlines()[:8])
        print(f"-- docs {len(docs)}; hits:\n{hits}")
    else: print(f"-- docs {len(docs)}; no search words")
R = recs(); print("\nSTATE: logged", len(R), "counted", len(counted(R)), "by repo", {r['repo']: 0 for r in []} or
      {k: sum(r['repo'] == k for r in counted(R)) for k in sorted({r['repo'] for r in counted(R)})})
