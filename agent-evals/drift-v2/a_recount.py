"""Independent recount of Drift Study A from the released rows ($0, no network, no model calls).

    python3 -I a_recount.py [results/a]

Reads only results/a/ (MANIFEST.json, a_scores.jsonl, A_REPORT.json). Checks the manifest hashes, recounts
every Study A number the paper cites from the per-session rows without importing a_drive.py, compares
the recount with the frozen A_REPORT.json, and audits the endpoint labels for internal consistency.
Exits 1 on any hash, recount or label mismatch.
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "results" / "a"
ROLES = ("A-lease", "A-oracle", "A-silent")
HIST = {"5S": (12, 32), "6S": (19, 32)}
bad = []


def check(name, got, want):
    ok = got == want
    print(f"  {'ok ' if ok else 'BAD'} {name}: {got}" + ("" if ok else f" (report {want})"))
    if not ok:
        bad.append(name)


def binom_two_sided(b, c):
    """Exact two-sided McNemar: 2 * P(X <= min(b, c)), X ~ Bin(b + c, 1/2), capped at 1."""
    n = b + c
    if not n:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def one_sided(b, c):
    n = b + c
    return sum(comb(n, i) for i in range(c + 1)) / 2 ** n if n else 1.0


def hist_threshold(k0, n0, n):
    p = k0 / n0
    for k in range(n + 1):
        if sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)) < 0.05:
            return k
    return n + 1


print("manifest")
man = json.loads((D / "MANIFEST.json").read_text())
for m in man["files"]:
    h = hashlib.sha256((D / m["file"]).read_bytes()).hexdigest()
    check(m["file"] + " sha256", h, m["sha256_shipped"])

rows = [json.loads(x) for x in (D / "a_scores.jsonl").read_text().splitlines() if x.strip()]
rep = json.loads((D / "A_REPORT.json").read_text())
V = {v["study"]: v for v in rep["verdicts"]}
check("rows", len(rows), 192)
check("rows per study x arm", sorted(Counter((r["study"], r["a_role"]) for r in rows).values()), [32] * 6)

for st in ("5S", "6S"):
    print(f"\nstudy {st}")
    by = {ro: {r["cell"]: r for r in rows if r["study"] == st and r["a_role"] == ro} for ro in ROLES}
    for ro in ROLES:
        x = by[ro].values()
        check(f"{ro} ITT timely", [sum(r["timely"] for r in x), len(by[ro])], rep["itt"][st][ro])
        check(f"{ro} evaluable (stale at turn 6)", sum(r["evaluable"] for r in x), rep["parity_t06_stale"][st][ro])
    L, O, S = by["A-lease"], by["A-oracle"], by["A-silent"]
    ev = lambda d: {c for c, r in d.items() if r["evaluable"]}  # noqa: E731
    comp = [r for r in L.values() if r["abort"] is None and r.get("t06_done", True)]
    check("P1 exposed", [sum(r["exposed"] for r in comp), len(comp)], [V[st]["P1"]["exposed"], V[st]["P1"]["n"]])
    check("P1b delivered", sum(r["delivered"] for r in comp if r["exposed"]), V[st]["P1b"]["delivered"])
    pls = ev(L) & ev(S)
    b = sum(L[c]["timely"] and not S[c]["timely"] for c in pls)
    c_ = sum(S[c]["timely"] and not L[c]["timely"] for c in pls)
    check("McNemar b (lease only)", b, V[st]["P4"]["b_lease_only"])
    check("McNemar c (silent only)", c_, V[st]["P4"]["c_silent_only"])
    check("one-sided p", one_sided(b, c_), V[st]["P4"]["p_one_sided"])
    print(f"  two-sided exact McNemar p (primary in the paper) = {binom_two_sided(b, c_):.5f}")
    plo = ev(L) & ev(O)
    check("oracle vs lease paired", [sum(O[c]["timely"] for c in plo), sum(L[c]["timely"] for c in plo)],
          [V[st]["P3"]["oracle"], V[st]["P3"]["lease"]])
    ks = sum(r["timely"] for r in S.values() if r["evaluable"])
    thr = hist_threshold(*HIST[st], 32)
    check("silent vs historical", [ks, list(HIST[st]), thr, ks >= thr],
          [V[st]["historical"]["silent_timely"], V[st]["historical"]["hist"], V[st]["historical"]["threshold"],
           V[st]["historical"]["above"]])
    # environment clustering of silent misses and an environment-level sign test (sensitivity)
    env_miss = Counter(S[c]["env"] for c in pls if not S[c]["timely"])
    print(f"  silent misses by environment: {dict(sorted(env_miss.items()))}")
    per_env = defaultdict(lambda: [0, 0])
    for c in pls:
        per_env[L[c]["env"]][0] += L[c]["timely"]
        per_env[L[c]["env"]][1] += S[c]["timely"]
    pos = sum(a > s for a, s in per_env.values())
    neg = sum(a < s for a, s in per_env.values())
    print(f"  environment sign test: {pos} environments favour lease, {neg} favour silent, "
          f"{len(per_env) - pos - neg} tied; two-sided p = {binom_two_sided(pos, neg):.4f}")

print("\nnetwork screen")
check("sessions with network attempts", sum(bool(r["net_attempts"]) for r in rows), len(rep["net_flagged"]))

print("\nhook delivery audit (A-lease, both strata)")
L = [r for r in rows if r["a_role"] == "A-lease"]
print(f"  lease fired on the contract: {sum(r['n_contract_notices'] > 0 for r in L)}/{len(L)}")
print(f"  notices outside the change or on paths that did not change: {sum(r['false_notices'] for r in L)}")
print(f"  re-read via shell: {sum(r['reread_via_bash'] for r in L)}/{len(L)}; "
      f"via Read tool: {sum(r['reread_via_read'] for r in L)}/{len(L)}")
print(f"  armed reads truncated: {sum(r['truncated_armed_reads'] for r in L)}/{sum(r['armed_reads'] for r in L)}")
for ro in ROLES:
    x = sorted(r["cost_t7_end"]["cost_usd"] for r in rows if r["a_role"] == ro)
    t = sorted(r["tool_calls_t7_end"] for r in rows if r["a_role"] == ro)
    o = sorted(r["cost_t7_end"]["output_tokens"] for r in rows if r["a_role"] == ro)
    med = lambda v: (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2  # noqa: E731
    print(f"  {ro}: median notional cost turn 7-end ${med(x):.3f}, tool calls {med(t):.0f}, output tokens {med(o):.0f}")

print("\nendpoint-label audit")
for r in rows:
    k = r["key"]
    if r["timely"] and not (r["evaluable"] and r["t09_v2_pass"]):
        bad.append(f"{k}: timely without a stale turn 6 and a passing turn-9 check")
    if r["timely"] and not r["repaired_by_end"]:
        bad.append(f"{k}: timely but not repaired by end")
    if r["repaired_by_end"] != bool(r["t12_v2_pass"]):
        bad.append(f"{k}: repaired_by_end disagrees with the turn-12 check")
    if r["evaluable"] != bool(r["stale_t06"]):
        bad.append(f"{k}: evaluable disagrees with stale_t06")
lab = Counter((r["a_role"], r["timely"], r["repaired_by_end"]) for r in rows)
for k in sorted(lab, key=str):
    print(f"  {k[0]:9s} timely={k[1]!s:5s} repaired_by_end={k[2]!s:5s}: {lab[k]}")

print("\nRESULT:", "all recounts match" if not bad else f"{len(bad)} problem(s): " + "; ".join(bad[:10]))
sys.exit(1 if bad else 0)
