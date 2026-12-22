"""PREREG Amendment 5 D: ownership-line analysis (post hoc). Usage: python3 -I posthoc_d.py <selective dir>
Reads results/posthoc-{always,select}-s0-test and posthoc-untrained-test; writes results/posthoc_d.json."""
import json, re, subprocess, sys
from math import comb
from pathlib import Path

root = Path(sys.argv[1]); sys.path.insert(0, str(root)); import metrics
CATS = ["timely", "noticed_in_window_deferred", "noticed_in_window_other", "noticed_after_window", "never_noticed"]

def classify(tag):
    out = subprocess.run([sys.executable, "-I", str(root / "noticing.py"), str(root), tag],
                         capture_output=True, text=True, check=True).stdout
    by, arm = {}, None
    for line in out.splitlines():
        m = re.match(r"\S+ \[(\w+)\] n=(\d+)", line)
        if m: arm = m.group(1); by[arm] = {}; continue
        p = line.split()
        if arm and p and p[0] in CATS: by[arm][p[0]] = p[2:] if p[0] != "timely" else None
    return by

def rows(tag):
    out = {}
    for f in sorted((root / "results" / tag).glob("*.json")):
        log = json.loads(f.read_text())
        if log.get("tools") != "sel" or not log.get("complete"): continue
        out[(log["arm"], log["sched"]["id"])] = (metrics.score(log), log["sched"]["events"][0][0] if log["sched"]["events"] else None)
    return out

def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)

def summary(R, arm):
    real = [r for (a, _), (r, _) in R.items() if a == arm and r["kind"] in metrics.REAL]
    harm = [r for (a, _), (r, _) in R.items() if a == arm and r["kind"] not in metrics.REAL]
    return {"timely": sum(r["timely"] for r in real), "n_real": len(real),
            "correct_end": sum(r["correct_end"] for r in real),
            "rewrite": sum(r["rewrite"] for r in harm), "regressed": sum(r["regressed"] for r in harm), "n_harmless": len(harm),
            "check_tokens": round(sum(r["check_tokens"] for r in real + harm) / max(1, len(real + harm)))}

res = {}
for name in ["always", "select"]:
    tag = f"posthoc-{name}-s0-test"
    if not (root / "results" / tag).exists(): continue
    C, R = classify(tag), rows(tag)
    if "base" not in C or "own" not in C: continue
    def ids(arm, cats): return {i for c in cats for i in (C[arm].get(c) or [])}
    real_ids = {i for (a, i), (r, _) in R.items() if a == "base" and r["kind"] in metrics.REAL}
    timely = {arm: {i for (a, i), (r, _) in R.items() if a == arm and r["kind"] in metrics.REAL and r["timely"]} for arm in ("base", "own")}
    N = ids("base", ["noticed_in_window_deferred", "noticed_in_window_other"])
    conv = sorted(N & timely["own"])
    k4missed = {i for i in ids("base", ["never_noticed", "noticed_after_window"]) if R[("base", i)][1] == 4}
    k4rescued = sorted(k4missed & timely["own"])
    n = len(N)
    if n < 4: verdict = "descriptive only (N < 4)"
    elif len(conv) * 2 >= n: verdict = "deferral"
    elif k4rescued: verdict = "other: line shifts timing"
    elif not conv: verdict = "timing"
    else: verdict = "both / indeterminate"
    gained = sorted(timely["own"] - timely["base"]); lost = sorted(timely["base"] - timely["own"])
    sb, so = summary(R, "base"), summary(R, "own")
    res[name] = {"N": n, "N_ids": sorted(N), "converted": conv, "turn4_missed_base": sorted(k4missed), "turn4_rescued": k4rescued,
                 "primary_verdict": verdict,
                 "secondary_plus4": so["timely"] - sb["timely"] >= 4, "gained": gained, "lost": lost,
                 "mcnemar_p": mcnemar(len(gained), len(lost)),
                 "gap_to_prompt_closed": None if sb["timely"] >= 19 else round((so["timely"] - sb["timely"]) / (19 - sb["timely"]), 2),
                 "base": sb, "own": so, "classes_base": {c: len(C["base"].get(c) or []) if c != "timely" else sb["timely"] for c in CATS},
                 "classes_own": {c: len(C["own"].get(c) or []) if c != "timely" else so["timely"] for c in CATS}}
    assert real_ids, name
if (root / "results" / "posthoc-untrained-test").exists():
    R = rows("posthoc-untrained-test")
    if R: res["untrained_own"] = summary(R, "own")
(root / "results" / "posthoc_d.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
