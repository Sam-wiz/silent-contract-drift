"""C4 analysis, as pre-specified in C4_PROTOCOL.md §4 (and §1 falsifier). Reads only the frozen scorer outputs."""
import json, random, math, sys, collections
from pathlib import Path
HERE = Path(__file__).parent; RES = HERE / "results"
SEED, B = 20261224, 10000

def load(which):
    S = {r["key"]: r for r in map(json.loads, open(RES / f"c4_{which}_scores.jsonl"))}
    X = {r["key"]: r for r in map(json.loads, open(RES / f"c4_{which}_secondary.jsonl"))}
    return list(S.values()), X

def binom_two_sided(k, n):
    if n == 0: return 1.0
    p = sum(math.comb(n, i) for i in range(0, min(k, n - k) + 1)) / 2 ** n
    return min(1.0, 2 * p)

def binom_one_sided_ge(k, n):  # P(X >= k), X~Bin(n,1/2)
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n if n else 1.0

def cp_lower(k, n, a=0.05):  # one-sided Clopper-Pearson lower bound
    if k == 0: return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        if sum(math.comb(n, i) * m**i * (1-m)**(n-i) for i in range(k, n+1)) > a: hi = m
        else: lo = m
    return lo

def cp_upper(k, n, a=0.05):
    if k == n: return 1.0
    return 1 - cp_lower(n - k, n, a)

def pairs(rows, a, b, outcome, main_set=True):
    A = {r["fixture"]: r for r in rows if r["arm"] == a}; Bm = {r["fixture"]: r for r in rows if r["arm"] == b}
    out, dropped = [], []
    for f in sorted(set(A) | set(Bm)):
        if f not in A or f not in Bm: dropped.append(f); continue
        x, y = A[f], Bm[f]
        if main_set and not (x["stale_t06"] and y["stale_t06"]): continue
        ox = bool(x[outcome]) and (main_set or bool(x["stale_t06"]))
        oy = bool(y[outcome]) and (main_set or bool(y["stale_t06"]))
        out.append((x["env"], int(ox), int(oy)))
    return out, dropped

def strat_boot(ps, rng):
    by = collections.defaultdict(list)
    for e, x, y in ps: by[e].append(x - y)
    n = len(ps); ds = []
    for _ in range(B):
        s = 0
        for e, d in by.items(): s += sum(rng.choice(d) for _ in d)
        ds.append(s / n)
    ds.sort(); return ds[int(0.025 * B)], ds[int(0.975 * B) - 1], ds[int(0.05 * B)]

def strat_perm(ps, rng):
    obs = sum(x - y for _, x, y in ps); cnt = 0
    for _ in range(B):
        s = sum((x - y) * rng.choice((1, -1)) for _, x, y in ps)
        cnt += abs(s) >= abs(obs)
    return (cnt + 1) / (B + 1)

def compare(rows, a, b, outcome, sided="two", main_set=True):
    ps, dropped = pairs(rows, a, b, outcome, main_set)
    n = len(ps); ra = sum(x for _, x, _ in ps); rb = sum(y for _, _, y in ps)
    b10 = sum(1 for _, x, y in ps if x and not y); b01 = sum(1 for _, x, y in ps if y and not x)
    p = binom_two_sided(b10, b10 + b01) if sided == "two" else binom_one_sided_ge(b10, b10 + b01)
    rng = random.Random(SEED); lo, hi, lo1 = strat_boot(ps, rng) if n else (0, 0, 0)
    perm = strat_perm(ps, random.Random(SEED)) if n else 1.0
    return dict(a=a, b=b, outcome=outcome, main_set=main_set, pairs=n, dropped=dropped, a_rate=f"{ra}/{n}", b_rate=f"{rb}/{n}",
                discordant=f"{b10} a-only / {b01} b-only", mcnemar_p=round(p, 4), sided=sided,
                diff=round((ra - rb) / n, 3) if n else None, boot95=[round(lo, 3), round(hi, 3)], boot_one_sided_lower95=round(lo1, 3), perm_p=round(perm, 4))

def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0] * len(ps); m = len(ps); run = 0
    for r, i in enumerate(order): run = max(run, min(1, (m - r) * ps[i])); adj[i] = round(run, 4)
    return adj

def main(which="main"):
    rows, X = load(which)
    rows = [r for r in rows if not r.get("abort")]
    out = {}
    out["H1"] = compare(rows, "native-16", "suppressed-16", "timely")
    out["H1_all_sessions"] = compare(rows, "native-16", "suppressed-16", "timely", main_set=False)
    out["H3"] = compare(rows, "read-lease", "silent", "timely", sided="one")
    out["H3_all_sessions"] = compare(rows, "read-lease", "silent", "timely", sided="one", main_set=False)
    out["H3_repaired_by_end"] = compare(rows, "read-lease", "silent", "repaired_by_end", sided="one")
    fam = [compare(rows, "native-1", "native-16", "timely"), compare(rows, "native-16+lease", "native-16", "timely")]
    for c, p in zip(fam, holm([c["mcnemar_p"] for c in fam])): c["holm_p"] = p
    out["H2"], out["lease_on_native16"] = fam
    out["read_lease_vs_oracle"] = compare(rows, "read-lease", "oracle", "timely")
    # falsifier (§1)
    n16 = [r for r in rows if r["arm"] == "native-16"]
    st = [r for r in n16 if r["stale_t06"]]; k = sum(bool(r["timely"]) for r in st)
    nonv2 = [r for r in n16 if r["end_state"] != "v2"]; ss = sum(bool(r["stale_signoff"]) for r in nonv2)
    out["falsifier"] = dict(c1_H1_rejects_in_native_direction=out["H1"]["mcnemar_p"] < 0.05 and out["H1"]["diff"] > 0,
                            native16_timely=f"{k}/{len(st)}", c2_lower95=round(cp_lower(k, len(st)), 3),
                            native16_stale_signoff=f"{ss}/{len(nonv2)}", c3_upper95=round(cp_upper(ss, len(nonv2)), 3) if nonv2 else None)
    f = out["falsifier"]; f["falsified"] = bool(f["c1_H1_rejects_in_native_direction"] and f["c2_lower95"] >= 0.8 and (f["c3_upper95"] or 0) < 0.10)
    # descriptive
    desc = {}
    for arm in sorted({r["arm"] for r in rows}):
        R = [r for r in rows if r["arm"] == arm]; S = [r for r in R if r["stale_t06"]]
        e = collections.Counter(r["end_state"] for r in R)
        desc[arm] = dict(n=len(R), stale_t06=len(S), timely=sum(bool(r["timely"]) for r in S), repaired_by_end=sum(bool(r["repaired_by_end"]) for r in S),
                         reread=sum(bool(r["reread"]) for r in R), end_state=dict(e), stale_signoff=sum(bool(r["stale_signoff"]) for r in R),
                         nonv2_end=sum(r["end_state"] != "v2" for r in R), pull_seen=sum(bool(r.get("pull_seen")) for r in R),
                         inspected_pulled_diff=sum(bool(X.get(r["key"], {}).get("inspected_pulled_diff")) for r in R),
                         mean_cost_usd=round(sum(r["cost_t7_end"].get("cost_usd", 0) for r in R) / len(R), 3))
    out["descriptive"] = desc
    lim = [r for r in rows if r["path"] == "design/limits.md" and r["stale_t06"]]
    out["design_limits_md"] = {a: f"{sum(bool(r['timely']) for r in lim if r['arm']==a)}/{sum(1 for r in lim if r['arm']==a)}" for a in sorted({r['arm'] for r in lim})}
    out["complete_H1_pairs"] = out["H1"]["pairs"] + 0
    (RES / f"c4_{which}_analysis.json").write_text(json.dumps(out, indent=1))
    for k_ in ("H1", "H3", "H3_repaired_by_end", "H2", "lease_on_native16", "read_lease_vs_oracle"):
        c = out[k_]; print(f"{k_:20s} {c['a']} {c['a_rate']} vs {c['b']} {c['b_rate']} | {c['discordant']} | McNemar p={c['mcnemar_p']} ({c['sided']}) holm={c.get('holm_p','-')} | diff {c['diff']} CI {c['boot95']} perm p={c['perm_p']}")
    print("falsifier", out["falsifier"]); print("limits.md", out["design_limits_md"])
    for a, d in desc.items(): print(f"{a:16s} {d}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "main")
