"""Per-start sign tests for the repair study (post hoc, added 2026-12-23 after external review).

    python3 cluster_tests.py     # reads results/repair-q{8,32}-regraded.jsonl

The 27 held-out histories come from 11 conversation starts (environment x agent model x trial); arms of
the same start share a prefix. Counting histories as independent overstates the evidence, so each start is
one unit: its repair count under condition X minus under Y, then a two-sided exact sign test over the starts
that differ. Also prints each condition's repair count under the run-time grader (Python 3.12, grade_312)
next to the regraded count (Python 3.15, the version the task's own check.py targets).

Strict rule (primary after the 2026-12-23 review): drop the two starts whose histories selected the heads
(billing-haiku-t2/t3; 6 held-out histories fork from them), leaving 9 starts and 21 histories.
"""
import json
import re
from collections import defaultdict
from math import comb


def sign_p(k, n):
    if n == 0:
        return 1.0
    tail = sum(comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def start(src):
    env, arm, model, t = re.match(r"p6-(\w+)-([\w_]+)-(\w+)-(t\d+)$", src).groups()
    return f"{env}-{model}-{t}"


SELECTION_STARTS = {"billing-haiku-t2", "billing-haiku-t3"}

for m, strict, key in [(m, s, k) for s in (True, False) for m in ("q8", "q32") for k in ("repaired", "grade_312")]:
    rows = [json.loads(line) for line in open(f"results/repair-{m}-regraded.jsonl")]
    if strict:
        rows = [r for r in rows if start(r["src"]) not in SELECTION_STARTS]
    for r in rows:
        r["_rep"] = bool(r["repaired"]) if key == "repaired" else bool(r["grade_312"].get("repaired"))
    by = defaultdict(lambda: defaultdict(int))
    for r in rows:
        by[start(r["src"])][r["cond"]] += r["_rep"]
    conds = sorted({r["cond"] for r in rows})
    tot = {c: sum(bool(r["repaired"]) for r in rows if r["cond"] == c) for c in conds}
    old = {c: sum(bool(r["grade_312"].get("repaired")) for r in rows if r["cond"] == c) for c in conds}
    print(f"{m} {'strict' if strict else 'all'} starts, grade={'3.15' if key == 'repaired' else '3.12'}: "
          f"{len(by)} starts, {len(rows) // len(conds)} histories")
    print("  repaired (regraded / run-time grader):", {c: f"{tot[c]}/{old[c]}" for c in conds})
    for x, y in (("T", "R"), ("N", "G"), ("F", "G"), ("G", "A")):
        d = [by[s][x] - by[s][y] for s in by]
        pos, neg = sum(v > 0 for v in d), sum(v < 0 for v in d)
        print(f"  {x} vs {y}: starts {pos} for, {neg} against, {len(d) - pos - neg} tied; sign p = {sign_p(pos, pos + neg):.4f}")
