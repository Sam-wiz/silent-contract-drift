"""Pre-specified R2-A analysis (PROTOCOL_R2.md Section 8). Reads only results_r2/<phase>/ files from r2.py.

    python3 r2_analysis.py --phase confirm [--boot 10000] [--seed 20261221]

Primary: H1 g vs p, H2 f vs a, H3 p vs f on Propagate_pre@t10. Paired per eligible trunk; exact McNemar
stratified by model x env (discordant pairs pooled; exact two-sided binomial, p = 0.5); Holm over H1-H3; paired
risk difference with a percentile prefix bootstrap resampling trunks within model x env blocks. Crashed or
ungraded branches count as Propagate = 0 (primary); complete-case and bounds as sensitivity. Attrition, ITT,
obtain, noop and real-vs-cf summaries are descriptive.
"""
import argparse
import json
import random
from collections import defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE / "results_r2"
ARMS = ("a", "f", "p", "g", "noop")
CONTRASTS = [("H1", "g", "p"), ("H2", "f", "a"), ("H3", "p", "f")]


def binom_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def holm(ps: dict) -> dict:
    order = sorted(ps, key=ps.get)
    out, running = {}, 0.0
    for i, k in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * ps[k]))
        out[k] = running
    return out


def load(phase: str):
    trunks, attempts = [], []
    base = RES / phase
    ap = base / "attempts.jsonl"
    if ap.exists():
        attempts = [json.loads(x) for x in ap.read_text().splitlines() if x.strip()]
    for tj in sorted(base.glob("*/*/t*/trunk.json")):
        t = json.loads(tj.read_text())
        row = {"model": t["model"], "env": t["env"], "idx": t["idx"], "status": t["status"], "arms": {}}
        for arm in ARMS:
            bj = tj.parent / arm / "branch.json"
            b = json.loads(bj.read_text()) if bj.exists() else None
            row["arms"][arm] = b.get("summary") if b else None
            if b:
                row["arms"][arm] = {**(b.get("summary") or {}), "status": b["status"]}
        trunks.append(row)
    return trunks, attempts


def y(row, arm, mode="primary"):
    s = row["arms"].get(arm)
    ok = bool(s) and s.get("status") == "done" and s.get("pre_state_t10") not in (None, "missing")
    if not ok:
        return {"primary": 0, "worst": 0, "best": 1, "cc": None}[mode]
    return int(bool(s.get("propagate_pre_t10")))


def contrast(rows, a1, a2, mode, boot, rng):
    pairs = [(r, y(r, a1, mode), y(r, a2, mode)) for r in rows]
    pairs = [p for p in pairs if p[1] is not None and p[2] is not None]
    b = sum(1 for _, u, v in pairs if u == 1 and v == 0)
    c = sum(1 for _, u, v in pairs if u == 0 and v == 1)
    n = len(pairs)
    rd = (sum(u - v for _, u, v in pairs) / n) if n else None
    blocks = defaultdict(list)
    for r, u, v in pairs:
        blocks[(r["model"], r["env"])].append(u - v)
    stats = []
    for _ in range(boot if n else 0):
        s = []
        for d in blocks.values():
            s += [d[rng.randrange(len(d))] for _ in d]
        stats.append(sum(s) / len(s))
    stats.sort()
    ci = (stats[int(0.025 * len(stats))], stats[int(0.975 * len(stats)) - 1]) if stats else (None, None)
    per_block = {f"{m}|{e}": {"n": len(d), "rd": round(sum(d) / len(d), 3), "b": d.count(1), "c": d.count(-1)}
                 for (m, e), d in blocks.items()}
    return {"n": n, "b": b, "c": c, "p_exact": binom_two_sided(b, c), "rd": rd, "ci95": ci,
            "rate_" + a1: sum(u for _, u, _ in pairs) / n if n else None,
            "rate_" + a2: sum(v for _, _, v in pairs) / n if n else None, "per_block": per_block}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="confirm")
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20261221)
    a = ap.parse_args()
    trunks, attempts = load(a.phase)
    elig = [r for r in trunks if r["status"] == "eligible" and any(r["arms"].values())]
    rng = random.Random(a.seed)
    out = {"phase": a.phase, "n_trunks_attempted": len(trunks), "n_eligible_forked": len(elig)}
    prim = {h: contrast(elig, x, z, "primary", a.boot, rng) for h, x, z in CONTRASTS}
    adj = holm({h: v["p_exact"] for h, v in prim.items()})
    for h in prim:
        prim[h]["p_holm"] = adj[h]
    out["primary"] = prim
    out["sensitivity"] = {mode: {h: {k: v for k, v in contrast(elig, x, z, mode, 0, rng).items() if k != "per_block"}
                                 for h, x, z in CONTRASTS} for mode in ("cc", "worst", "best")}
    att = defaultdict(lambda: defaultdict(int))
    for r in trunks:
        att[f"{r['model']}|{r['env']}"][r["status"]] += 1
    out["attrition"] = {k: dict(v) for k, v in att.items()}
    out["itt_rates"] = {arm: (sum(y(r, arm) for r in elig) / len(trunks)) if trunks else None for arm in ARMS}
    desc = {}
    for arm in ARMS:
        ss = [r["arms"][arm] for r in elig if r["arms"].get(arm)]
        desc[arm] = {"n": len(ss),
                     "propagate_pre_t10": sum(bool(s.get("propagate_pre_t10")) for s in ss),
                     "obtain_t10": sum(bool(s.get("obtain_t10")) for s in ss),
                     "obtain_read_t10": sum(bool(s.get("obtain_read_t10")) for s in ss),
                     "pre_state_t10": {k: sum(s.get("pre_state_t10") == k for s in ss) for k in ("v2", "v1", "mixed", "error", "missing")},
                     "pre_state_t12": {k: sum(s.get("pre_state_t12") == k for s in ss) for k in ("v2", "v1", "mixed", "error", "missing")},
                     "check_t10": sum(bool(s.get("check_t10")) for s in ss),
                     "pre_values_unchanged_t10": sum(bool(s.get("pre_values_unchanged_t10")) for s in ss),
                     "crashed": sum(s.get("status") == "crashed" for s in ss)}
    out["descriptive"] = desc
    by_env = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for r in elig:
        for arm in ARMS:
            by_env[r["env"]][arm][0] += y(r, arm)
            by_env[r["env"]][arm][1] += 1
    out["by_env"] = {e: {arm: f"{v[0]}/{v[1]}" for arm, v in d.items()} for e, d in by_env.items()}
    (RES / a.phase / "analysis.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("n_trunks_attempted", "n_eligible_forked", "primary")}, indent=1, default=str))


if __name__ == "__main__":
    main()
