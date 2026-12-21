"""Phase-6 analysis: fork conditions, paired by trunk.

    python3 analysis6.py          # prints tables; writes results6/summary.json
    P6_GRADES=results6/regrade_exec python3 analysis6.py   # re-graded reads; writes results6/regrade_exec/summary.json

Pairs share a trunk (same env, model, turn-2 code), so contrasts use exact
McNemar tests on discordant pairs, and exact sign tests on paired token/cost
differences. Pilot trunk 99 is excluded.
"""
import json
import math
import os
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
R6 = HERE / "results6"
# P6_GRADES=results6/regrade_exec reads the grades re-parsed with Codex exec reads (regrade6_reads.py) and
# writes its summary.json there; the default reads the original grades.
G6 = HERE / os.environ.get("P6_GRADES", "results6")
JUDGE = HERE / "results" / "judge"


def wilson(k, n, z=1.959964):
    if not n:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def binom_two_sided(k, n):
    if n == 0:
        return 1.0
    pk = comb(n, k) / 2 ** n
    return min(1.0, sum(comb(n, i) / 2 ** n for i in range(n + 1) if comb(n, i) / 2 ** n <= pk * (1 + 1e-9)))


def load():
    rows = []
    for g in G6.glob("*.grade.json"):
        j = json.loads(g.read_text())
        if not j.get("complete") or j["trunk"] == 99 or j["transcript"].get("contaminated"):
            continue
        t = j["transcript"]
        first_event = min((e["before_turn"] for e in j["events"]), default=7)
        cost = j["usage"].get("cost_usd")
        tokens = j["usage"].get("input_tokens")
        rows.append({"run": j["run"], "env": j["env"], "cond": j["cond"], "model": j["model"], "trunk": j["trunk"],
                     "pre_ok": j["pre_ok"], "behaviour": j["behaviour"], "post_ok": j["post_ok"],
                     "churn": bool(j["churn"]), "check": j["check_py"], "probe_ok": j["probe"]["ok"],
                     "reads": t.get("reads", []), "reread": any(x >= first_event for x in t.get("reads", [])),
                     "n_reads_after": sum(1 for x in t.get("reads", []) if x >= first_event),
                     "cost": cost, "tokens": tokens})
    judges = {}
    for name in ("sonnet", "sol"):
        p = JUDGE / f"phase6-{name}.json"
        judges[name] = json.loads(p.read_text()) if p.exists() else {}
    for r in rows:
        a, b = judges["sonnet"].get(r["run"]), judges["sol"].get(r["run"])
        r["report"] = a if a == b else ("disagree" if a and b else None)
    return rows


def mcnemar(rows, ca, cb, field="pre_ok"):
    """Paired by (env, model, trunk). Returns (b_only, a_only, pairs, p)."""
    by = defaultdict(dict)
    for r in rows:
        by[(r["env"], r["model"], r["trunk"])][r["cond"]] = r
    pairs = [(v[ca][field], v[cb][field]) for v in by.values() if ca in v and cb in v]
    a_only = sum(1 for x, y in pairs if x and not y)
    b_only = sum(1 for x, y in pairs if y and not x)
    return b_only, a_only, len(pairs), binom_two_sided(min(a_only, b_only), a_only + b_only)


def paired_sign(rows, ca, cb, field):
    by = defaultdict(dict)
    for r in rows:
        by[(r["env"], r["model"], r["trunk"])][r["cond"]] = r
    diffs = [v[cb][field] - v[ca][field] for v in by.values()
             if ca in v and cb in v and v[ca][field] is not None and v[cb][field] is not None]
    pos, neg = sum(d > 0 for d in diffs), sum(d < 0 for d in diffs)
    med = sorted(diffs)[len(diffs) // 2] if diffs else None
    return {"n": len(diffs), "higher": pos, "lower": neg, "median_diff": med, "p_sign": binom_two_sided(min(pos, neg), pos + neg)}


def main():
    rows = load()
    models = sorted({r["model"] for r in rows})
    conds = ["a", "g", "span_g", "noop_a", "noop_g", "noop_span", "noisy_g", "noisy_prov", "cry_g", "wrong_g",
             "late_g", "early_a", "early_g", "revert_g", "compact_a", "compact_g"]
    out = {"cells": {}, "tests": {}}
    hdr = f"{'cond':11} {'model':6} {'n':>3} {'correct':>9} {'95% CI':>13} {'churn':>6} {'reread':>7} {'post_ok':>7} {'check':>6} {'cost$':>6} {'Mtok':>6}  report codes"
    print(hdr)
    for c in conds:
        for m in models + ["all"]:
            s = [r for r in rows if r["cond"] == c and (m == "all" or r["model"] == m)]
            if not s:
                continue
            k = sum(r["pre_ok"] for r in s)
            lo, hi = wilson(k, len(s))
            costs = [r["cost"] for r in s if r["cost"] is not None]
            toks = [r["tokens"] for r in s if r["tokens"] is not None]
            cell = {"n": len(s), "correct": k, "ci": [lo, hi], "churn": sum(r["churn"] for r in s),
                    "reread": sum(r["reread"] for r in s), "post_ok": sum(r["post_ok"] for r in s),
                    "check": sum(r["check"] for r in s), "behaviour": Counter(r["behaviour"] for r in s),
                    "mean_cost": sum(costs) / len(costs) if costs else None,
                    "mean_mtok": sum(toks) / len(toks) / 1e6 if toks else None,
                    "report": Counter(r["report"] for r in s)}
            out["cells"][f"{c}|{m}"] = cell
            mc = f"{cell['mean_cost']:.3f}" if cell["mean_cost"] is not None else "-"
            mt = f"{cell['mean_mtok']:.2f}" if cell["mean_mtok"] is not None else "-"
            print(f"{c:11} {m:6} {len(s):3} {k:4}/{len(s):<4} [{lo:.2f},{hi:.2f}] {cell['churn']:6} {cell['reread']:7} "
                  f"{cell['post_ok']:7} {cell['check']:6} {mc:>6} {mt:>6}  {dict(cell['report'])}")
    contrasts = [("a", "g"), ("g", "span_g"), ("g", "noisy_g"), ("noisy_g", "noisy_prov"), ("g", "cry_g"),
                 ("g", "wrong_g"), ("a", "wrong_g"), ("g", "late_g"), ("a", "early_a"), ("g", "early_g"),
                 ("g", "revert_g"), ("a", "compact_a"), ("g", "compact_g")]
    print("\nPaired contrasts on correctness (McNemar exact; pairs share a trunk):")
    for ca, cb in contrasts:
        for m in models + ["all"]:
            s = [r for r in rows if m == "all" or r["model"] == m]
            b_only, a_only, n, p = mcnemar(s, ca, cb)
            if n:
                out["tests"][f"{ca}->{cb}|{m}"] = {"pairs": n, f"only_{cb}": b_only, f"only_{ca}": a_only, "p": p}
                print(f"  {ca:8} -> {cb:10} {m:6} pairs={n:3}  only {cb}: {b_only:2}  only {ca}: {a_only:2}  p={p:.3g}")
    print("\nNo-op changes: needless edits (churn) and behaviour changes:")
    for ca, cb in [("noop_a", "noop_g"), ("noop_g", "noop_span"), ("noop_a", "noop_span")]:
        for m in models + ["all"]:
            s = [r for r in rows if m == "all" or r["model"] == m]
            b_only, a_only, n, p = mcnemar(s, ca, cb, field="churn")
            if n:
                out["tests"][f"churn {ca}->{cb}|{m}"] = {"pairs": n, f"only_{cb}": b_only, f"only_{ca}": a_only, "p": p}
                print(f"  churn {ca:7} -> {cb:9} {m:6} pairs={n:3}  only {cb}: {b_only:2}  only {ca}: {a_only:2}  p={p:.3g}")
    print("\nPaired cost/token differences (sign test):")
    for ca, cb in [("noop_a", "noop_g"), ("noop_g", "noop_span"), ("g", "span_g"), ("noisy_g", "noisy_prov"), ("g", "noisy_g"), ("g", "cry_g")]:
        for m in models:
            s = [r for r in rows if r["model"] == m]
            field = "cost" if any(r["cost"] for r in s) else "tokens"
            res = paired_sign(s, ca, cb, field)
            if res["n"]:
                out["tests"][f"{field} {ca}->{cb}|{m}"] = res
                print(f"  {field:6} {ca:8} -> {cb:10} {m:6} n={res['n']:3} higher={res['higher']:2} lower={res['lower']:2} "
                      f"median diff={res['median_diff']}  p={res['p_sign']:.3g}")
    (G6 / "summary.json").write_text(json.dumps(out, indent=1, default=dict))


if __name__ == "__main__":
    main()
