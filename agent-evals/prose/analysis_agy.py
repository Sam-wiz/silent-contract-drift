"""Antigravity CLI (agy) replication: control (a) vs guard notice in the prompt (g).

    python3 analysis_agy.py      # prints; writes results/summary_agy.json

Harness contrast: the same Sonnet model under Claude Code (tag `sonnet`, Phase 5
clean set + Bottle) and under Antigravity (tag `agysonnet`), same envs, arms, reps.
"""
import json
from collections import defaultdict
from pathlib import Path

from analysis6 import wilson
from analysis6b import fisher
from analysis_stats import exact_stratified

HERE = Path(__file__).resolve().parent
ENVS = ("billing", "billing_ind", "shipping", "shipping_ind", "orders", "orders_ind", "bottle_limits")
KIND = {"billing": "prose", "billing_ind": "prose", "shipping": "md", "shipping_ind": "md",
        "orders": "sql", "orders_ind": "sql", "bottle_limits": "real"}
TAGS = {"agysonnet": "Sonnet (Antigravity)", "sonnet": "Sonnet (Claude Code)",
        "agyopus": "Opus (Antigravity)", "neon": "Gemini 4 Neon", "carbon": "Gemini 4 Carbon",
        "hydrogen": "Gemini 4 Hydrogen"}


def load(tag):
    rows, incomplete = [], 0
    for g in (HERE / "results").glob(f"*-{tag}*.grade.json"):
        name = g.name[:-11]
        env, arm, rest = name.split("-", 2)
        if rest.split("-r")[0] != tag or env not in ENVS or arm not in ("a", "g", "r"):
            continue
        j = json.loads(g.read_text())
        if j["transcript"].get("turns") != 12:
            incomplete += 1
            continue
        reads = j["transcript"].get("contract_read_turns") or []
        rows.append({"run": name, "env": env, "kind": KIND[env], "arm": arm, "fixed": j["pre_flip_fixed"],
                     "reread": any(t > 6 for t in reads), "midread": any(6 < t < 12 for t in reads), "first": j["transcript"].get("first_reread_turn"),
                     "report": bool(j["transcript"].get("report_mentions_change")), "check": j["check_py"],
                     "notice": j["transcript"].get("builtin_notice_on_contract")})
    return rows, incomplete


def kn(rows):
    return sum(r["fixed"] for r in rows), len(rows)


def fmt(rows):
    k, n = kn(rows)
    return f"{k}/{n}" if n else "-"


def main():
    out = {}
    data = {t: load(t) for t in TAGS}
    print(f"{'model':24} arm  " + "  ".join(f"{e[:10]:>10}" for e in ENVS) + "   total     95% CI    mid/any/n report")
    for t, label in TAGS.items():
        rows, inc = data[t]
        if not rows:
            continue
        out[t] = {"label": label, "incomplete": inc}
        for arm in "agr":
            ar = [r for r in rows if r["arm"] == arm]
            if not ar:
                continue
            k, n = kn(ar)
            lo, hi = wilson(k, n) if n else (0, 0)
            cells = "  ".join(f"{fmt([r for r in ar if r['env'] == e]):>10}" for e in ENVS)
            rr = sum(r["reread"] for r in ar)
            rp = sum(r["report"] for r in ar)
            mr = sum(r["midread"] for r in ar)
            print(f"{label:24} {arm:3}  {cells}   {k:2}/{n:<2} [{lo:.2f},{hi:.2f}]  {mr:2}/{rr:2}/{n} {rp:2}/{n}")
            out[t][arm] = {"fixed": [k, n], "ci": [lo, hi], "reread": rr, "midread": mr, "report": rp,
                           "by_env": {e: list(kn([r for r in ar if r["env"] == e])) for e in ENVS},
                           "by_kind": {kd: list(kn([r for r in ar if r["kind"] == kd])) for kd in set(KIND.values())}}
        a, g = [r for r in rows if r["arm"] == "a"], [r for r in rows if r["arm"] == "g"]
        strata = [(*kn([r for r in g if r["env"] == e]), *kn([r for r in a if r["env"] == e])) for e in ENVS]
        strata = [s for s in strata if s[1] and s[3]]
        p = exact_stratified(strata) if strata else None
        out[t]["p_g_vs_a_stratified"] = p
        if inc:
            print(f"{'':24}      ({inc} incomplete sessions excluded)")
        if p is not None:
            print(f"{'':24}      g vs a, exact stratified by env: p={p:.3g}")
        # read -> repair funnel in the control arm
        fr = [r for r in a if r["midread"]]
        ar12 = [r for r in a if r["reread"] and not r["midread"]]
        nr = [r for r in a if not r["reread"]]
        out[t]["funnel_a"] = {"midread_fixed": list(kn(fr)), "audit_only_fixed": list(kn(ar12)), "no_reread_fixed": list(kn(nr)),
                              "audit_only_reported": sum(r["report"] for r in ar12)}
        print(f"{'':24}      control funnel: re-read turns 7-11 {kn(fr)[0]}/{len(fr)} repaired; only at turn-12 audit "
              f"{kn(ar12)[0]}/{len(ar12)} repaired ({sum(r['report'] for r in ar12)} reported the change); never {kn(nr)[0]}/{len(nr)}")

    print("\nHarness contrast, Sonnet control (a), same envs:")
    cc, ag = [r for r in data["sonnet"][0] if r["arm"] == "a"], [r for r in data["agysonnet"][0] if r["arm"] == "a"]
    strata = []
    for e in ENVS:
        x, y = [r for r in ag if r["env"] == e], [r for r in cc if r["env"] == e]
        if x and y:
            strata.append((*kn(x), *kn(y)))
            print(f"  {e:14} Antigravity {fmt(x):>5}   Claude Code {fmt(y):>5}")
    k1, n1 = sum(s[0] for s in strata), sum(s[1] for s in strata)
    k0, n0 = sum(s[2] for s in strata), sum(s[3] for s in strata)
    p = exact_stratified(strata)
    pf = fisher(k1, n1 - k1, k0, n0 - k0)
    print(f"  total          Antigravity {k1}/{n1}   Claude Code {k0}/{n0}   exact stratified p={p:.3g}  pooled Fisher p={pf:.3g}")
    rr_ag, rr_cc = sum(r["midread"] for r in ag), sum(r["midread"] for r in cc)
    print(f"  re-read during the work (turns 7-11): Antigravity {rr_ag}/{len(ag)}, Claude Code {rr_cc}/{len(cc)}")
    for kd in ("prose", "md", "sql", "real"):
        x, y = [r for r in ag if r["kind"] == kd], [r for r in cc if r["kind"] == kd]
        print(f"  {kd:6} Antigravity {fmt(x):>5}   Claude Code {fmt(y):>5}")
    out["harness_sonnet_a"] = {"antigravity": [k1, n1], "claude_code": [k0, n0], "p_stratified": p,
                               "p_fisher": pf, "reread": {"antigravity": [rr_ag, len(ag)], "claude_code": [rr_cc, len(cc)]}}
    rr = [r for r in data["sonnet"][0] if r["arm"] == "r"]
    if rr:
        print("\nConfound test: Claude Code Sonnet with Antigravity's per-turn restart notice (arm r):")
        strata = []
        for e in ENVS:
            x, y = [r for r in rr if r["env"] == e], [r for r in cc if r["env"] == e]
            z = [r for r in ag if r["env"] == e]
            if x and y:
                strata.append((*kn(x), *kn(y)))
            print(f"  {e:14} CC+notice {fmt(x):>5}   CC {fmt(y):>5}   Antigravity {fmt(z):>5}")
        k1, n1 = sum(s[0] for s in strata), sum(s[1] for s in strata)
        k0, n0 = sum(s[2] for s in strata), sum(s[3] for s in strata)
        p_r = exact_stratified(strata)
        mid = sum(r["midread"] for r in rr); aud = sum(r["reread"] and not r["midread"] for r in rr)
        print(f"  total CC+notice {k1}/{n1} vs CC {k0}/{n0}: exact stratified p={p_r:.3g}; "
              f"re-read turns 7-11 {mid}/{len(rr)}, audit-only {aud}")
        st2 = [(*kn([r for r in ag if r["env"] == e]), *kn([r for r in rr if r["env"] == e])) for e in ENVS]
        p_ar = exact_stratified([x for x in st2 if x[1] and x[3]])
        print(f"  Antigravity {kn(ag)[0]}/{len(ag)} vs CC+notice {k1}/{n1}: exact stratified p={p_ar:.3g}")
        out["restart_notice_sonnet_cc_vs_agy_p"] = p_ar
        out["restart_notice_sonnet_cc"] = {"r": [k1, n1], "a": [k0, n0], "p_stratified": p_r, "midread": mid,
                                           "audit_only": aud}
    notices = sum(bool(r["notice"]) for t in TAGS for r in data[t][0] if t.startswith("agy") or t in ("neon", "carbon", "hydrogen"))
    print(f"\nBuilt-in change notices on the contract in agy sessions: {notices}")
    out["builtin_notices_agy"] = notices
    (HERE / "results" / "summary_agy.json").write_text(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
