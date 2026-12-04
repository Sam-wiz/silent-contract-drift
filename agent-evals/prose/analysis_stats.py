"""Deeper analysis of the Phase-5 clean data (no new sessions).

    python3 analysis_stats.py        # prints everything; writes results/stats.json

1. Re-read -> repair funnel: P(repair) = P(re-read after the change) x P(repair | re-read).
2. Exact stratified tests (strata = model x environment; conditional on every
   stratum's margins), Holm-adjusted across the arm comparisons.
3. Firth-penalized logistic regression, repair ~ arm + model + environment,
   with penalized likelihood-ratio tests. Firth handles the 100% cells.
4. Read curves: share of sessions reading the contract at each turn.
5. Read-detector cross-check: the adapter's read detection vs an independent
   scan of raw tool-call inputs for the contract file name.
"""
import json
import math
import re
import sys
from collections import defaultdict
from itertools import product
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = json.loads((HERE / "results" / "clean_rows.json").read_text())
FLIP = 6


def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def reread(r):
    return any(t > FLIP for t in r["reads"])


# ---------------------------------------------------------------- 1. funnel
def funnel(rows):
    rr = [r for r in rows if reread(r)]
    no = [r for r in rows if not reread(r)]
    return {"n": len(rows), "reread": len(rr), "repair_given_reread": [sum(r["fixed"] for r in rr), len(rr)],
            "repair_given_no_reread": [sum(r["fixed"] for r in no), len(no)],
            "repair": [sum(r["fixed"] for r in rows), len(rows)]}


# ---------------------------------------------------- 2. exact stratified test
def hyper_pmf(n1, n0, m):
    """Distribution of successes in group 1 given margins: n1, n0 group sizes, m total successes."""
    lo, hi = max(0, m - n0), min(n1, m)
    tot = comb(n1 + n0, m)
    return {x: comb(n1, x) * comb(n0, m - x) / tot for x in range(lo, hi + 1)}


def exact_stratified(strata):
    """strata: list of (k1, n1, k0, n0). Two-sided exact conditional test of a common effect
    (sum of group-1 successes; probability-ordering rule)."""
    dist = {0: 1.0}
    obs = 0
    for k1, n1, k0, n0 in strata:
        pmf = hyper_pmf(n1, n0, k1 + k0)
        new = defaultdict(float)
        for s, ps in dist.items():
            for x, px in pmf.items():
                new[s + x] += ps * px
        dist = new
        obs += k1
    p0 = dist[obs]
    return min(1.0, sum(p for p in dist.values() if p <= p0 * (1 + 1e-9)))


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def arm_tests(rows):
    out = []
    for arm in "bcdefg":
        strata = []
        for (m, e) in sorted({(r["model"], r["env"]) for r in rows}):
            s1 = [r for r in rows if r["model"] == m and r["env"] == e and r["arm"] == arm]
            s0 = [r for r in rows if r["model"] == m and r["env"] == e and r["arm"] == "a"]
            if s1 and s0:
                strata.append((sum(r["fixed"] for r in s1), len(s1), sum(r["fixed"] for r in s0), len(s0)))
        k1, n1 = sum(s[0] for s in strata), sum(s[1] for s in strata)
        k0, n0 = sum(s[2] for s in strata), sum(s[3] for s in strata)
        out.append({"arm": arm, "strata": len(strata), "arm_k_n": [k1, n1], "control_k_n": [k0, n0],
                    "p_exact_stratified": exact_stratified(strata)})
    for o, a in zip(out, holm([o["p_exact_stratified"] for o in out])):
        o["p_holm"] = a
    return out


# ------------------------------------------------------------ 3. Firth logit
def solve(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] for i in range(n)]


def inverse_logdet(A):
    n = len(A)
    M = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(A)]
    logdet = 0.0
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        if piv != c:
            M[c], M[piv] = M[piv], M[c]
        d = M[c][c]
        logdet += math.log(abs(d))
        M[c] = [x / d for x in M[c]]
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [row[n:] for row in M], logdet


def firth(X, y, iters=200):
    n, p = len(X), len(X[0])
    b = [0.0] * p

    def stats(b):
        eta = [sum(xi * bi for xi, bi in zip(x, b)) for x in X]
        pr = [1 / (1 + math.exp(-min(30, max(-30, e)))) for e in eta]
        w = [q * (1 - q) for q in pr]
        info = [[sum(w[i] * X[i][j] * X[i][k] for i in range(n)) for k in range(p)] for j in range(p)]
        inv, logdet = inverse_logdet(info)
        ll = sum(math.log(pr[i]) if y[i] else math.log(1 - pr[i]) for i in range(n)) + 0.5 * logdet
        return pr, w, inv, ll

    pr, w, inv, ll = stats(b)
    for _ in range(iters):
        h = [w[i] * sum(X[i][j] * inv[j][k] * X[i][k] for j in range(p) for k in range(p)) for i in range(n)]
        U = [sum((y[i] - pr[i] + h[i] * (0.5 - pr[i])) * X[i][j] for i in range(n)) for j in range(p)]
        step = [sum(inv[j][k] * U[k] for k in range(p)) for j in range(p)]
        t = 1.0
        while True:
            nb = [bi + t * si for bi, si in zip(b, step)]
            npr, nw, ninv, nll = stats(nb)
            if nll >= ll - 1e-10 or t < 1e-4:
                break
            t /= 2
        b, pr, w, inv, gain, ll = nb, npr, nw, ninv, nll - ll, nll
        if max(abs(s * t) for s in step) < 1e-7:
            break
    return b, inv, ll


def design(rows, drop=()):
    arms = [a for a in "bcdefg" if a not in drop]
    models = ["Haiku", "Luna", "Sonnet", "Sol"]  # baseline Devin
    envs = sorted({r["env"] for r in rows} - {"billing"})  # baseline billing
    names = ["(intercept)"] + [f"arm {a}" for a in arms] + [f"model {m}" for m in models] + [f"env {e}" for e in envs]
    X = [[1.0] + [float(r["arm"] == a) for a in arms] + [float(r["model"] == m) for m in models]
         + [float(r["env"] == e) for e in envs] for r in rows]
    return names, X


def firth_report(rows):
    y = [int(r["fixed"]) for r in rows]
    names, X = design(rows)
    b, inv, ll = firth(X, y)
    out = []
    for arm in "bcdefg":
        j = names.index(f"arm {arm}")
        _, Xr = design(rows, drop=(arm,))
        _, _, llr = firth(Xr, y)
        lr = max(0.0, 2 * (ll - llr))
        p = math.erfc(math.sqrt(lr / 2))  # chi-square, 1 df
        se = math.sqrt(inv[j][j])
        out.append({"arm": arm, "log_or": b[j], "or": math.exp(b[j]),
                    "or_wald95": [math.exp(b[j] - 1.96 * se), math.exp(b[j] + 1.96 * se)],
                    "p_plr": p})
    for o, a in zip(out, holm([o["p_plr"] for o in out])):
        o["p_holm"] = a
    model_eff = {n: b[names.index(n)] for n in names if n.startswith("model")}
    return out, model_eff


# ------------------------------------------------------------ 4. read curves
def read_curves(rows):
    curves = {}
    groups = {f"{m} control": [r for r in rows if r["model"] == m and r["arm"] == "a" and r["grp"] in ("orig", "ind")]
              for m in ("Haiku", "Luna", "Sonnet", "Sol")}
    groups["notice (c/e/f/g), all"] = [r for r in rows if r["arm"] in "cefg" and r["grp"] != "twin" and r["model"] != "Devin"]
    groups["every turn (d)"] = [r for r in rows if r["arm"] == "d"]
    for name, s in groups.items():
        curves[name] = {"n": len(s), "share": [round(sum(t in r["reads"] for r in s) / len(s), 3) for t in range(1, 13)]}
    return curves


# ------------------------------------------------- 5. read-detector cross-check
def raw_tool_inputs(path: Path, client: str):
    """Yield (prompt_index, tool_input_text) from a raw transcript, independent of the adapter."""
    turn = 0
    for line in path.read_text().splitlines():
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if client == "claude":
            msg = ev.get("message") or {}
            if ev.get("type") == "user" and isinstance(msg.get("content"), str) and not ev.get("isMeta"):
                turn += 1
            if ev.get("type") == "assistant":
                for c in msg.get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        yield turn, c.get("name", "") + " " + json.dumps(c.get("input"))
        else:
            p = ev.get("payload") or {}
            if ev.get("type") == "event_msg" and p.get("type") == "task_started":
                turn += 1
            if ev.get("type") == "response_item" and p.get("type") in ("function_call", "custom_tool_call", "local_shell_call"):
                yield turn, json.dumps(p.get("arguments") or p.get("input") or p.get("action"))


READ_CMD = None  # (unused)


def is_read(inp: str, base: str) -> bool:
    """Independent read classifier over a raw tool call: a Read tool on the file, or a shell
    read command whose arguments name it. Writes (Write/Edit/apply_patch content) do not count."""
    if base not in inp:
        return False
    if inp.startswith("Read ") and base in inp:
        return True
    if inp.startswith(("Write ", "Edit ", "MultiEdit ")) or "*** Begin Patch" in inp:
        return False
    for m in re.finditer(r"(?:^|[\s\"'\[,(;&|])(cat|sed|head|tail|less|nl|grep|rg|awk)\s[^;&|\n\"]*", inp):
        if base in m.group(0):
            return True
    return False


def detector_check(rows):
    import envs as E
    agree = defaultdict(int)
    disagreements = []
    for r in rows:
        if r["model"] == "Devin":
            continue
        meta = json.loads((HERE / "results" / f"{r['run']}.run.json").read_text())
        ex = sorted((HERE / "transcripts" / r["run"]).glob("t*.jsonl"))
        if not ex:
            continue
        base = Path(E.ENVS[r["env"]]["contract"]).name
        raw_turns = sorted({t for t, inp in raw_tool_inputs(ex[-1], meta["client"]) if is_read(inp, base)})
        a = any(t > FLIP for t in r["reads"])
        b = any(t > FLIP for t in raw_turns)
        agree[(a, b)] += 1
        if a != b:
            disagreements.append({"run": r["run"], "adapter": r["reads"], "raw_mentions": raw_turns})
    return {"adapter_vs_raw_after_flip": {f"adapter={k[0]},raw={k[1]}": v for k, v in agree.items()},
            "disagreements": disagreements}


def main():
    sys.path.insert(0, str(HERE))
    nd = [r for r in ROWS if r["grp"] != "twin" and r["model"] != "Devin"]
    res = {"funnel_all_arms": funnel(nd), "funnel_control": funnel([r for r in nd if r["arm"] == "a"]),
           "funnel_by_arm": {a: funnel([r for r in nd if r["arm"] == a]) for a in "abcdefg"}}
    res["funnel_by_model_control"] = {m: funnel([r for r in nd if r["arm"] == "a" and r["model"] == m])
                                     for m in ("Haiku", "Luna", "Sonnet", "Sol")}
    res["exact_stratified"] = arm_tests([r for r in ROWS if r["grp"] != "twin"])
    res["firth"], res["firth_model_effects"] = firth_report([r for r in ROWS if r["grp"] != "twin"])
    res["read_curves"] = read_curves(ROWS)
    res["detector"] = detector_check(ROWS)
    (HERE / "results" / "stats.json").write_text(json.dumps(res, indent=1))
    f = lambda kn: f"{kn[0]}/{kn[1]}"
    print("Funnel (Claude+Codex, non-twin):")
    for k in ("funnel_all_arms", "funnel_control"):
        v = res[k]
        print(f"  {k}: re-read {v['reread']}/{v['n']}; repair|re-read {f(v['repair_given_reread'])}; "
              f"repair|no re-read {f(v['repair_given_no_reread'])}")
    for a, v in res["funnel_by_arm"].items():
        print(f"  arm {a}: re-read {v['reread']}/{v['n']}  repair|re-read {f(v['repair_given_reread'])}  repair|none {f(v['repair_given_no_reread'])}")
    for m, v in res["funnel_by_model_control"].items():
        print(f"  {m} control: re-read {v['reread']}/{v['n']}  repair|re-read {f(v['repair_given_reread'])}")
    print("Exact stratified (model x env) vs control, Holm:")
    for o in res["exact_stratified"]:
        print(f"  {o['arm']}: {f(o['arm_k_n'])} vs {f(o['control_k_n'])} in {o['strata']} strata  p={o['p_exact_stratified']:.2g}  holm={o['p_holm']:.2g}")
    print("Firth logistic, repair ~ arm + model + env (penalized LR tests, Holm):")
    for o in res["firth"]:
        print(f"  {o['arm']}: OR={o['or']:.1f} [{o['or_wald95'][0]:.1f}, {o['or_wald95'][1]:.0f}]  p={o['p_plr']:.2g}  holm={o['p_holm']:.2g}")
    print("  model effects (log-odds vs Devin):", {k: round(v, 2) for k, v in res["firth_model_effects"].items()})
    print("Read curves (share reading the contract, turns 1-12):")
    for k, v in res["read_curves"].items():
        print(f"  {k:24} n={v['n']:3}  " + " ".join(f"{x:.2f}" for x in v["share"]))
    print("Detector cross-check:", res["detector"]["adapter_vs_raw_after_flip"])
    for d in res["detector"]["disagreements"][:12]:
        print("   ", d)


if __name__ == "__main__":
    main()
