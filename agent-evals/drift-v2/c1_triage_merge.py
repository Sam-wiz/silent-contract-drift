"""Merge subagent triage proposals (triage_out/block{1,2,3}.jsonl), validate them, and write a review
sheet of proposals the owner must check: every exclusion/U0 on a truncated-or-empty patch (ilya
condition) and every `forward`. Final decisions are written separately by the owner (C1_EXCLUSIONS.jsonl)."""
import json, glob, pathlib, sys
BLOCKS = {1: range(1, 135), 2: range(135, 268), 3: range(268, 401)}
RULES = {"U0", "I1", "I2", "I3", "I5", "E1", "E2", "E3", "E4", "E5", None}
props, problems = {}, []
for b, rng in BLOCKS.items():
    p = pathlib.Path(f"triage_out/block{b}.jsonl")
    if not p.exists():
        problems.append(f"block{b}: missing"); continue
    rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    ns = [r["n"] for r in rows]
    if ns != list(rng):
        problems.append(f"block{b}: n sequence wrong ({len(ns)} rows)")
    for r in rows:
        if r.get("proposed_decision") not in ("excluded", "forward"): problems.append(f"n{r['n']}: bad decision")
        if r.get("proposed_rule") not in RULES: problems.append(f"n{r['n']}: bad rule {r.get('proposed_rule')}")
        if r["proposed_decision"] == "forward" and r.get("proposed_rule"): problems.append(f"n{r['n']}: forward with rule")
        r["proposer"] = f"subagent-block{b}"
        props[r["n"]] = r
trunc = set()
for p in glob.glob("triage_input/n*.json"):
    d = json.load(open(p))
    if any(f["patch_truncated"] or not f["patch"] for f in d["files"]): trunc.add(d["n"])
review = [dict(r, truncated=r["n"] in trunc) for n, r in sorted(props.items())
          if r["proposed_decision"] == "forward" or r["n"] in trunc]
pathlib.Path("triage_out/review_sheet.jsonl").write_text("".join(json.dumps(r) + "\n" for r in review))
from collections import Counter
print("proposals:", len(props), "| problems:", problems[:10])
print("decisions:", Counter(r["proposed_decision"] for r in props.values()))
print("rules:", Counter(r["proposed_rule"] for r in props.values()))
print("to review:", len(review), "(forward:", sum(r["proposed_decision"] == "forward" for r in review),
      "| truncated exclusions:", sum(r["proposed_decision"] == "excluded" for r in review), ")")
