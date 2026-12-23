"""PREREG Amendment 6 scorer (post hoc). Usage: python3 -I posthoc_e_score.py <selective dir>
Reads results/posthoc-e-select-s2-test (conditions base, base2, own, placebo); writes results/posthoc_e.json."""
import json, re, subprocess, sys
from math import comb
from pathlib import Path

root = Path(sys.argv[1]); sys.path.insert(0, str(root)); import metrics
TAG = "posthoc-e-select-s2-test"
CONDS = ("base", "base2", "own", "placebo")
WINDOW = ("noticed_in_window_deferred", "noticed_in_window_other")

def classify():
    out = subprocess.run([sys.executable, "-I", str(root / "noticing.py"), str(root), TAG],
                         capture_output=True, text=True, check=True).stdout
    by, arm = {}, None
    for line in out.splitlines():
        m = re.match(r"\S+ \[(\w+)\] n=(\d+)", line)
        if m: arm = m.group(1); by[arm] = {}; continue
        p = line.split()
        if arm and p and p[0] != "timely" and p[0].startswith(("noticed", "never")): by[arm][p[0]] = p[2:]
    return by

def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)

R = {}
for f in sorted((root / "results" / TAG).glob("*.json")):
    log = json.loads(f.read_text())
    if log.get("tools") != "sel" or not log.get("complete"): continue
    R[(log["arm"], log["sched"]["id"])] = metrics.score(log)
C = classify()
real = sorted({i for (a, i), r in R.items() if a == "base" and r["kind"] in metrics.REAL})
harm = sorted({i for (a, i), r in R.items() if a == "base" and r["kind"] not in metrics.REAL})
timely = {c: {i for i in real if R.get((c, i), {}).get("timely")} for c in CONDS}
N = sorted({i for k in WINDOW for i in C.get("base", {}).get(k, [])})
conv = {c: sorted(set(N) & timely[c]) for c in ("base2", "own", "placebo")}
n = len(N)
if n < 4:
    verdict = "descriptive only (N < 4)"
else:
    ok = (2 * len(conv["own"]) >= n and 4 * len(conv["base2"]) <= n and len(conv["own"]) > len(conv["placebo"]))
    verdict = "supported" if ok else "not supported"
pair = {}
for a, b in (("own", "base2"), ("own", "placebo"), ("own", "base"), ("base2", "base")):
    g, l = sorted(timely[a] - timely[b]), sorted(timely[b] - timely[a])
    pair[f"{a}_vs_{b}"] = {"gained": g, "lost": l, "mcnemar_p": mcnemar(len(g), len(l))}
summ = {c: {"timely": len(timely[c]), "n_real": len(real),
            "correct_end": sum(R[(c, i)]["correct_end"] for i in real if (c, i) in R),
            "rewrite": sum(R[(c, i)]["rewrite"] for i in harm if (c, i) in R),
            "regressed": sum(R[(c, i)]["regressed"] for i in harm if (c, i) in R), "n_harmless": len(harm),
            "classes": {k: len(v) for k, v in C.get(c, {}).items()}} for c in CONDS}
res = {"N": n, "N_ids": N, "converted": conv, "verdict": verdict, "paired": pair, "summary": summ,
       "complete_runs": {c: sum(1 for (a, _) in R if a == c) for c in CONDS}}
(root / "results" / "posthoc_e.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
