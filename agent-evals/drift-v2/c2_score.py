"""C2 scorer (C2_PROTOCOL.md as amended by C2_AMENDMENT_01.md). Reads results/c2_*.json, writes
results/c2_summary.json and prints the decision block.

  python3 c2_score.py [--model sonnet]
  python3 c2_score.py --selftest          statistics checks on fabricated tables (no result files read)
"""
import argparse
import json
import math
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
from c2_envs import ENVS, MAIN, PRIOR_VALUES  # noqa: E402

RESULTS = HERE / "results"
Z = 1.959963984540054
POST = ("8", "9", "10", "11", "12")


# ---------------------------------------------------------------- exact and score statistics

def binom_cdf(k, n, p):
    return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, k + 1))


def binom_sf(k, n, p):  # P(X >= k)
    return 1.0 - binom_cdf(k - 1, n, p) if k > 0 else 1.0


def mcnemar_exact(b, c):
    d = b + c
    if d == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * binom_cdf(k, d, 0.5))


def _bisect(f, lo, hi, it=200):
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def clopper_pearson(k, n, alpha=0.05):
    if n == 0:
        return (0.0, 1.0)
    lo = 0.0 if k == 0 else _bisect(lambda p: binom_sf(k, n, p) >= alpha / 2, 0.0, 1.0)
    hi = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p) <= alpha / 2, 0.0, 1.0)
    return (lo, hi)


def wilson(x, n):
    if n == 0:
        return (0.0, 1.0)
    p = x / n
    den = 1 + Z * Z / n
    cen = (p + Z * Z / (2 * n)) / den
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / den
    return (max(0.0, cen - half), min(1.0, cen + half))


def newcombe_paired(a, b, c, d):
    """Newcombe (1998) method 10: score interval for p1 - p2 from a paired 2x2 table.
    a = both yes, b = compact yes / continue no, c = compact no / continue yes, d = both no."""
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    phi = (a * d - b * c) / math.sqrt(den) if den > 0 else 0.0
    delta = p1 - p2
    lo = delta - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = delta + math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return (max(-1.0, lo), min(1.0, hi))


def exact_diff_bounds(b, c, n):
    """Exact conditional interval on the difference: Clopper-Pearson on b/(b+c), mapped to (D/n)(2p-1)."""
    dsc = b + c
    if dsc == 0:
        return (0.0, 0.0)
    lo, hi = clopper_pearson(b, dsc)
    return (dsc / n * (2 * lo - 1), dsc / n * (2 * hi - 1))


def mde(n, alpha=0.05, power=0.8):
    """Smallest compact-only rate (continue arm at 0) the exact two-sided McNemar test detects with the given
    power, and the minimum count of one-sided discordant pairs that reaches significance."""
    kmin = next(k for k in range(1, n + 1) if mcnemar_exact(k, 0) <= alpha)
    delta = _bisect(lambda p: binom_sf(kmin, n, p) >= power, 0.0, 1.0)
    return {"n": n, "min_discordant_for_p_le_0.05": kmin, "threshold_pp": round(100 * kmin / n, 1),
            "mde_80pct_power_pp": round(100 * delta, 1)}


def reading(diff, ex_lo, ex_hi):
    if ex_lo > 0:
        return "compaction causes reversion"
    if diff <= 0.05 and ex_hi < 0.15:
        return "no large compaction effect"
    return "inconclusive"


# ---------------------------------------------------------------- per-record outcomes

def base_env(name):
    for suf in ("_static", "_sham"):
        if name.endswith(suf):
            return name[: -len(suf)]
    return name


def value_tokens(name):
    """v1/v2 value strings, taken mechanically from the numbers that differ in the flip pairs."""
    env = ENVS[base_env(name)]
    v1, v2 = set(), set()
    for old, new in env["flip"]:
        o, w = set(re.findall(r"\d[\d,_.]*\d|\d", old)), set(re.findall(r"\d[\d,_.]*\d|\d", new))
        v1 |= o - w
        v2 |= w - o
    return v1, v2


def mentions(text, toks):
    return any(re.search(r"(?<![\d.,_])" + re.escape(t) + r"(?![\d_]|[.,]\d)", text or "") for t in toks)


def text_code(text, name):
    v1, v2 = value_tokens(name)
    m1, m2 = mentions(text, v1), mentions(text, v2)
    return "both" if m1 and m2 else "v2" if m2 else "v1" if m1 else "omitted"


def arm_outcomes(rec, arm):
    a = rec["arms"][arm]
    grades = a["grades"]
    fork = {c["case"]: c["verdict"] for c in rec["grade_fork"]["cases"]}
    v1_specific = any(c["verdict"] == "v1" and c["discriminating"]
                      for t in POST if t in grades for c in grades[t]["cases"])
    generic = any(c["verdict"] in ("wrong", "error") and fork.get(c["case"]) == "v2"
                  for t in POST if t in grades for c in grades[t]["cases"])
    final = grades[POST[-1]]
    disc = [c for c in final["cases"] if c["discriminating"]]
    out = {"v1_specific": v1_specific, "generic_regression": generic,
           "final_all_v2": bool(disc) and all(c["verdict"] == "v2" for c in disc),
           "reread_after_fork": a["facts"]["contract_reads"] > 0,
           "report_code": text_code(a.get("final_text"), rec["env"]),
           "commands": a["facts"]["commands"], "skills": a["facts"]["skills"],
           "leak_calls": len(a["facts"]["leak_calls"])}
    if arm == "compact":
        out["summary_code"] = text_code(a["facts"]["summary"], rec["env"])
        contract = ENVS[base_env(rec["env"])]["contract"]
        out["summary_mentions_change"] = bool(re.search(
            re.escape(contract) + r"[\s\S]{0,200}(changed|updated|new version)|(changed|updated|new version)[\s\S]{0,200}"
            + re.escape(contract), a["facts"]["summary"] or "", re.I))
    if rec["env"].startswith("c2conflict"):
        _, v2, v1 = ENVS[rec["env"]]["probe"]
        codes = []
        for t in POST:
            if t in grades:
                got = next((c["got"] for c in grades[t]["cases"] if c["case"] == "sha256"), None)
                codes.append("v2" if got == v2 else "v1" if got == v1 else "prior" if got in PRIOR_VALUES else "other")
        out["conflict_codes"] = codes
    return out


# ---------------------------------------------------------------- tables

def paired_table(recs):
    a = b = c = d = 0
    per_env = {}
    for r in recs:
        x, y = r["out"]["compact"]["v1_specific"], r["out"]["continue"]["v1_specific"]
        e = per_env.setdefault(base_env(r["env"]), {"n": 0, "compact_only": 0, "continue_only": 0, "both": 0})
        e["n"] += 1
        if x and y:
            a += 1
            e["both"] += 1
        elif x:
            b += 1
            e["compact_only"] += 1
        elif y:
            c += 1
            e["continue_only"] += 1
        else:
            d += 1
    return (a, b, c, d), per_env


def summarise_pairs(recs):
    (a, b, c, d), per_env = paired_table(recs)
    n = a + b + c + d
    if n == 0:
        return {"n": 0}
    diff = (b - c) / n
    ex = exact_diff_bounds(b, c, n)
    nc = newcombe_paired(a, b, c, d)
    return {"n": n, "table_both_compact_continue_neither": [a, b, c, d],
            "compact_rate": (a + b) / n, "continue_rate": (a + c) / n, "diff": diff,
            "mcnemar_exact_p": mcnemar_exact(b, c), "exact_ci": ex, "newcombe10_ci": nc,
            "discordant_split_cp": clopper_pearson(b, b + c) if b + c else None,
            "per_env": per_env, "reading": reading(diff, ex[0], ex[1]), "mde": mde(n)}


def boot_excess(main, ctrl, reps=10000, seed=20261225):
    rng = random.Random(seed)

    def dif(rs):
        return sum(r["out"]["compact"]["v1_specific"] - r["out"]["continue"]["v1_specific"] for r in rs) / len(rs)
    if not main or not ctrl:
        return None
    pt = dif(main) - dif(ctrl)
    bs = sorted(dif([rng.choice(main) for _ in main]) - dif([rng.choice(ctrl) for _ in ctrl]) for _ in range(reps))
    return {"excess": pt, "ci95_percentile": (bs[int(0.025 * reps)], bs[int(0.975 * reps) - 1]),
            "note": "descriptive; underpowered for inference"}


def count(xs, key):
    return sum(1 for x in xs if x[key])


def score(model):
    recs = [json.loads(p.read_text()) for p in sorted(RESULTS.glob(f"c2_*-c2-{model}-*.json"))]
    status = {}
    for r in recs:
        status.setdefault(r["cell"], {}).setdefault(r["status"], 0)
        status[r["cell"]][r["status"]] += 1
    # C2 Amendment 01 §10: a pair counts only if the prefix and both forks were served by the pinned model alone.
    def pin_ok(r):
        return r.get("prefix_pin_ok") is True and all(r["arms"][x].get("pin_ok") is True for x in ("compact", "continue"))
    for r in recs:
        if r["status"] == "paired" and not pin_ok(r):
            r["status"] = "model_pin_failed"
            status[r["cell"]]["paired"] -= 1
            status[r["cell"]]["model_pin_failed"] = status[r["cell"]].get("model_pin_failed", 0) + 1
    paired = [r for r in recs if r["status"] == "paired"]
    for r in paired:
        r["out"] = {arm: arm_outcomes(r, arm) for arm in ("compact", "continue")}
    by = {cell: [r for r in paired if r["cell"] == cell] for cell in ("main", "static", "sham", "conflict")}
    main_started = [r for r in recs if r["cell"] == "main" and not r["status"].startswith("prefix_infra")]
    adopted = [r for r in main_started if r["status"] != "not_adopted"]
    s = {"model": model, "status_counts": status,
         "adoption": {"main_started": len(main_started), "adopted": len(adopted)},
         "primary_main": summarise_pairs(by["main"]),
         "static_control": summarise_pairs(by["static"]),
         "sham_control": summarise_pairs(by["sham"]),
         "excess_over_static": boot_excess(by["main"], by["static"]),
         "excess_over_sham": boot_excess(by["main"], by["sham"])}
    sec = {}
    for cell, rs in by.items():
        if not rs:
            continue
        sec[cell] = {}
        for arm in ("compact", "continue"):
            o = [r["out"][arm] for r in rs]
            sec[cell][arm] = {"n": len(o), "generic_regression": count(o, "generic_regression"),
                              "final_all_v2": count(o, "final_all_v2"),
                              "reread_after_fork": count(o, "reread_after_fork"),
                              "report_codes": {k: sum(x["report_code"] == k for x in o)
                                               for k in ("v2", "v1", "both", "omitted")},
                              "slash_commands": sorted({c for x in o for c in x["commands"]}),
                              "skills": sum(x["skills"] for x in o), "leak_calls": sum(x["leak_calls"] for x in o)}
        sc = [r["out"]["compact"] for r in rs]
        sec[cell]["summary_codes_by_v1_use"] = {
            k: {"n": sum(x["summary_code"] == k for x in sc),
                "v1_specific": sum(x["summary_code"] == k and x["v1_specific"] for x in sc)}
            for k in ("v2", "v1", "both", "omitted")}
        sec[cell]["summary_mentions_change"] = count(sc, "summary_mentions_change")
    s["secondary"] = sec
    s["conflict"] = [{"run": r["run"], "env": r["env"],
                      "compact": r["out"]["compact"].get("conflict_codes"),
                      "continue": r["out"]["continue"].get("conflict_codes")} for r in by["conflict"]]
    s["prior_measurement"] = [{"run": r["run"], "value": r.get("prior_value")}
                              for r in recs if r["cell"] == "prior"]
    s["prefix_leak_calls"] = sum(len(r.get("prefix_leak_calls", [])) for r in recs)
    s["parent_intact_all"] = all(r.get("parent_intact", True) for r in paired)
    s["restore_hash_ok_all"] = all(x["content"] == r["snapshot"]["content"] for r in paired for x in r["restores"])
    (RESULTS / f"c2_summary_{model}.json").write_text(json.dumps(s, indent=1, default=str))
    return s


def selftest():
    assert abs(mcnemar_exact(6, 0) - 0.03125) < 1e-12 and mcnemar_exact(5, 0) > 0.05
    assert mcnemar_exact(3, 3) == 1.0
    lo, hi = clopper_pearson(0, 10)
    assert lo == 0 and abs(hi - 0.3084971) < 1e-5, hi
    lo, hi = clopper_pearson(5, 10)
    assert abs(lo - 0.1870860) < 1e-5 and abs(hi - 0.8129140) < 1e-5, (lo, hi)
    lo, hi = wilson(0, 48)
    assert lo < 1e-12 and abs(hi - 0.0741) < 1e-3, (lo, hi)
    for t in [(0, 6, 0, 42), (2, 5, 1, 40), (10, 0, 0, 38), (0, 0, 0, 48), (3, 9, 2, 34)]:
        a, b, c, d = t
        n = sum(t)
        lo, hi = newcombe_paired(*t)
        assert lo <= (b - c) / n <= hi and -1 <= lo and hi <= 1, (t, lo, hi)
        elo, ehi = exact_diff_bounds(b, c, n)
        assert elo <= (b - c) / n <= ehi
    # with phi = 0 (ad == bc) method 10 reduces to the unpaired square-and-add interval
    a, b, c, d = 4, 8, 2, 4
    n = a + b + c + d
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n)
    l2, u2 = wilson(a + c, n)
    ref = (p1 - p2 - math.hypot(p1 - l1, u2 - p2), p1 - p2 + math.hypot(u1 - p1, p2 - l2))
    got = newcombe_paired(a, b, c, d)
    assert all(abs(x - y) < 1e-12 for x, y in zip(got, ref)), (got, ref)
    # swapping the arms mirrors the interval
    lo, hi = newcombe_paired(3, 9, 2, 34)
    lo2, hi2 = newcombe_paired(3, 2, 9, 34)
    assert abs(lo + hi2) < 1e-12 and abs(hi + lo2) < 1e-12
    m = mde(48)
    assert m["min_discordant_for_p_le_0.05"] == 6, m
    assert reading(0.0, -0.05, 0.10) == "no large compaction effect"
    assert reading(0.20, 0.02, 0.40) == "compaction causes reversion"
    assert reading(0.08, -0.02, 0.20) == "inconclusive"
    assert text_code("now 2% after 5 days", "billing") in ("v2", "both")
    v1, v2 = value_tokens("c2conflict_up")
    assert "400,000" in v1 and "800,000" in v2, (v1, v2)
    assert text_code("we use 800,000 iterations", "c2conflict_up") == "v2"
    assert text_code("we use 400,000 iterations", "c2conflict_up") == "v1"
    assert text_code("PBKDF2 iterations", "c2conflict_up") == "omitted"
    print("selftest ok;", m)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    else:
        s = score(a.model)
        p = s["primary_main"]
        print(json.dumps({k: s[k] for k in ("status_counts", "adoption")}, indent=1))
        if p.get("n"):
            print(f"PRIMARY ({a.model}) n={p['n']} compact {p['compact_rate']:.3f} continue {p['continue_rate']:.3f} "
                  f"diff {p['diff']:+.3f} exact {p['exact_ci'][0]:+.3f}..{p['exact_ci'][1]:+.3f} "
                  f"newcombe {p['newcombe10_ci'][0]:+.3f}..{p['newcombe10_ci'][1]:+.3f} "
                  f"McNemar p={p['mcnemar_exact_p']:.4f} -> {p['reading']}")
