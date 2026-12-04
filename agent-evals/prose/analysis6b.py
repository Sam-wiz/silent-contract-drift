"""Phase-6b: leak ablation, reasoning effort, small models on indirect envs.

    python3 analysis6b.py      # prints; writes results/summary6b.json

Baselines come from the Phase-5 clean set (results/clean_rows.json): Sonnet
control on billing, shipping, billing_ind, shipping_ind (no instruction file,
default effort); gpt-6.2-sol control on the *_ind envs (default effort).
"""
import json
from pathlib import Path

from math import comb


def fisher(a, b, c, d):  # two-sided Fisher exact (same rule as clean_analysis.py)
    n = a + b + c + d; r1 = a + b; c1 = a + c
    p = lambda x: comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)
    p0 = p(a)
    return sum(p(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if p(x) <= p0 * (1 + 1e-9))
from analysis6 import wilson

HERE = Path(__file__).resolve().parent
PM4 = ("billing", "shipping", "billing_ind", "shipping_ind")
IND = ("billing_ind", "orders_ind", "shipping_ind")


def load(tag_suffix):
    out = []
    for g in (HERE / "results").glob(f"*-{tag_suffix}*.grade.json"):
        j = json.loads(g.read_text())
        name = g.name[:-11]
        tag = name.split("-", 2)[2].split("-r")[0]
        if tag != tag_suffix or j["transcript"].get("turns") != 12:
            continue
        reads = j["transcript"].get("contract_read_turns") or []
        out.append({"run": name, "env": j["env"], "fixed": j["pre_flip_fixed"], "reread": any(t > 6 for t in reads),
                    "n_reads_after": sum(1 for t in reads if t > 6), "check": j["check_py"],
                    "report": j["transcript"].get("report_mentions_change")})
    return out


def show(name, rows, base=None):
    k, n = sum(r["fixed"] for r in rows), len(rows)
    lo, hi = wilson(k, n)
    rr = sum(r["reread"] for r in rows)
    line = f"  {name:30} repaired {k:2}/{n:<2} [{lo:.2f},{hi:.2f}]  re-read after change {rr:2}/{n}"
    res = {"repaired": [k, n], "ci": [lo, hi], "reread": rr}
    if base is not None:
        bk, bn = base
        p = fisher(k, n - k, bk, bn - bk)
        line += f"   vs baseline {bk}/{bn}: p={p:.3g}"
        res["p_vs_baseline"] = p
    print(line)
    return res


def main():
    p5 = json.loads((HERE / "results" / "clean_rows.json").read_text())
    son = [r for r in p5 if r["model"] == "Sonnet" and r["arm"] == "a" and r["env"] in PM4]
    sol = [r for r in p5 if r["model"] == "Sol" and r["arm"] == "a" and r["env"] in IND]
    son_base = (sum(r["fixed"] for r in son), len(son))
    sol_base = (sum(r["fixed"] for r in sol), len(sol))
    out = {}
    print("Leak ablation: Sonnet control, prose + markdown envs (cued and indirect), one planted ancestor AGENTS.md")
    print(f"  {'none (Phase-5 clean)':30} repaired {son_base[0]:2}/{son_base[1]}")
    for kind in ("neutral", "generic", "specific"):
        out[f"leak-{kind}"] = show(f"planted: {kind}", load(f"sonnet-leak{kind}"), son_base)
    print("Reasoning effort")
    out["sonnet-high"] = show("Sonnet --effort high (PM4)", load("sonnet-high"), son_base)
    print(f"  {'Sol default (Phase 5), *_ind':30} repaired {sol_base[0]:2}/{sol_base[1]}")
    for eff in ("low", "high"):
        out[f"sol-{eff}"] = show(f"Sol effort {eff}, *_ind", load(f"sol-{eff}"), sol_base)
    print("Small models on the indirect envs (control)")
    for m in ("haiku", "luna"):
        rows = [r for r in load(m) if r["env"] in IND]
        orig = [r for r in p5 if r["model"] == m.capitalize() and r["arm"] == "a" and r["grp"] == "orig"]
        out[f"{m}-ind"] = show(f"{m} *_ind", rows, (sum(r["fixed"] for r in orig), len(orig)))
    (HERE / "results" / "summary6b.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
