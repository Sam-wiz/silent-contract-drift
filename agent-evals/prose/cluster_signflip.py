"""Per-trunk exact sign-flip tests for the timing/naming forks (12 trunks, 5 conditions each).

Usage: python3 cluster_signflip.py <agent-evals/prose> <out.json>
Run after the original analysis (analysis_tn.py); replaces pooled McNemar tests, which treat the five forks of a trunk as independent.
"""
import glob, json, itertools, sys
from collections import defaultdict
from pathlib import Path
H = Path(sys.argv[1])
rows = [json.load(open(f)) for f in sorted(glob.glob(str(H / "results_tn" / "*-tn-*.json"))) if not f.endswith(".trunk.json")]
rows = [r for r in rows if r.get("complete")]
T = defaultdict(dict)
for r in rows:
    T[(r["env"], r["model"], r["trunk"])][r["cond"]] = int(bool(r["grade"]["pre_flip_fixed"]))
print("trunks", len(T), "complete", all(len(v) == 5 for v in T.values()))
def signflip(d):
    # exact two-sided sign-flip permutation test on per-trunk differences
    obs = abs(sum(d)); n = 0; ge = 0
    for s in itertools.product([1, -1], repeat=len(d)):
        n += 1; ge += abs(sum(a * b for a, b in zip(s, d))) >= obs - 1e-12
    return ge / n
tests = {
 "timing: post(G+N) - pre(G+N)": lambda v: (v["Gpost"] + v["Npost"]) - (v["Gpre"] + v["Npre"]),
 "timing generic only: Gpost - Gpre": lambda v: v["Gpost"] - v["Gpre"],
 "timing named only: Npost - Npre": lambda v: v["Npost"] - v["Npre"],
 "naming post: Npost - Gpost": lambda v: v["Npost"] - v["Gpost"],
 "naming pooled: (Npre+Npost) - (Gpre+Gpost)": lambda v: (v["Npre"] + v["Npost"]) - (v["Gpre"] + v["Gpost"]),
 "early cue vs silence: (Gpre+Npre)/2 - S": lambda v: (v["Gpre"] + v["Npre"]) / 2 - v["S"],
 "Gpre - S": lambda v: v["Gpre"] - v["S"],
 "Npre - S": lambda v: v["Npre"] - v["S"],
}
out = {}
for k, f in tests.items():
    d = [f(v) for v in T.values()]
    pos = sum(x > 0 for x in d); neg = sum(x < 0 for x in d)
    p = signflip(d)
    out[k] = {"trunks_for": pos, "trunks_against": neg, "ties": len(d) - pos - neg, "sum": sum(d), "p_exact_signflip": p}
    print(f"{k:45} for {pos:2} against {neg:2} ties {len(d)-pos-neg:2}  p={p:.4g}")
for c in ["S", "Gpre", "Npre", "Gpost", "Npost"]:
    print(c, sum(v[c] for v in T.values()), "/", len(T))
json.dump(out, open(sys.argv[2], "w"), indent=1)
# Holm step-down over the five contrasts reported in the paper (post hoc; no correction in the original analysis)
FAMILY = ["early cue vs silence: (Gpre+Npre)/2 - S", "timing: post(G+N) - pre(G+N)", "timing named only: Npost - Npre",
          "naming post: Npost - Gpost", "timing generic only: Gpost - Gpre"]
ps = sorted((out[k]["p_exact_signflip"], k) for k in FAMILY)
running = 0.0
for i, (p, k) in enumerate(ps):
    running = max(running, min(1.0, p * (len(ps) - i)))
    out[k]["p_holm_5"] = running
    print(f"Holm {k:45} p={p:.4g} adj={running:.4g} {'survives' if running < 0.05 else 'does not survive'}")
json.dump(out, open(sys.argv[2], "w"), indent=1)
