"""Post hoc sensitivity analysis for the C5 and C6 paired tests, with the environment as the cluster.

    python3 -E -s paper/tools/cluster_c56.py      # from the repo root; read-only, prints to stdout

The paper's C5 and C6 McNemar tests treat each fixture (one indirect silent session and its notice or
direct twin) as an independent pair, but the 32 fixtures of each study come from only four environments.
This script reads the released score rows (agent-evals/drift-v2/results/c5_*_scores.jsonl and
c6_*_scores.jsonl) and prints:

1. per-environment counts by arm and system (timely repair in the turn-9 tree; for the unchanged control,
   the original value kept at turn 9 and at the end);
2. for each paired comparison (notice vs indirect silent, direct vs indirect silent), on the same fixture
   pairs as the frozen analysis (matched on environment, contract path and set):
   - the exact McNemar test of the paper (fixture as the unit);
   - a two-sided exact conditional test stratified by environment (analysis_stats.exact_stratified), which
     removes differences in base rate between environments but still treats sessions within an
     environment as independent;
   - a two-sided exact sign test with the environment as the unit: an environment counts for the arm
     whose timely count on its pairs is higher, ties are dropped. With four environments the smallest
     possible two-sided p-value is 0.125.
All of this is post hoc and was not in the C5 or C6 protocols. C5 and C6 are kept separate, as their
protocols require.
"""
import json
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "agent-evals" / "drift-v2" / "results"
sys.path.insert(0, str(ROOT / "agent-evals" / "prose"))
from analysis_stats import exact_stratified  # noqa: E402  (read-only import)

STUDIES = {"C5": ("c5", {"Claude Code / Sonnet 5.6": "c5s", "Codex / GPT-6.3 Astra": "c5x"},
                  ("billing", "shipping", "orders", "retention")),
           "C6": ("c6", {"Claude Code / Sonnet 5.6": "c6s", "Codex / GPT-6.3 Astra": "c6x"},
                  ("loyalty", "rooms", "labels", "accounts"))}
ROLES = ("ind-silent", "ind-notice", "dir-silent", "unchanged")


def binom2(b, c):
    """Two-sided exact binomial (McNemar / sign test) on counts b and c."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def load(prefix, phase):
    f = RES / f"{prefix}_{phase}_scores.jsonl"
    return [json.loads(line) for line in f.read_text().splitlines() if line.strip()]


def pairs(rows, treat):
    """Fixture pairs exactly as in the frozen analyze(): key (base, path, set)."""
    sil = {(x["base"], x["path"], x["set"]): x for x in rows if x["role"] == "ind-silent"}
    out = []
    for y in rows:
        if y["role"] != treat:
            continue
        x = sil.get((y["base"], y["path"], y["set"]))
        if x:
            out.append((y["base"], bool(x.get("timely")), bool(y.get("timely"))))
    return out


def analyse(rows, envs, treat):
    pr = pairs(rows, treat)
    b = sum(s and not t for _, s, t in pr)
    c = sum(t and not s for _, s, t in pr)
    strata, env_rows, plus, minus = [], [], 0, 0
    for e in envs:
        p = [(s, t) for b_, s, t in pr if b_ == e]
        if not p:
            continue
        kt, ks = sum(t for _, t in p), sum(s for s, _ in p)
        strata.append((kt, len(p), ks, len(p)))
        env_rows.append((e, len(p), ks, kt))
        plus += kt > ks
        minus += kt < ks
    return {"pairs": len(pr), "silent_only": b, "treat_only": c, "mcnemar_p": binom2(b, c),
            "stratified_p": exact_stratified(strata), "env_for": plus, "env_against": minus,
            "env_ties": len(env_rows) - plus - minus, "sign_p": binom2(plus, minus), "env_rows": env_rows}


def results():
    """Every comparison, keyed (study, system, treat). Used by rebuild_stats.py."""
    out = {}
    for study, (prefix, systems, envs) in STUDIES.items():
        for name, phase in systems.items():
            rows = load(prefix, phase)
            for treat in ("ind-notice", "dir-silent"):
                out[(study, name, treat)] = analyse(rows, envs, treat)
    return out


def main():
    print("Post hoc sensitivity: C5 and C6 paired tests with the environment as the cluster.")
    print("Not preregistered. C5 and C6 are reported separately and not pooled.\n")
    res = results()
    for study, (prefix, systems, envs) in STUDIES.items():
        for name, phase in systems.items():
            rows = load(prefix, phase)
            print(f"== {study}, {name} ({prefix}_{phase}_scores.jsonl, {len(rows)} rows)")
            print(f"   {'environment':12}" + "".join(f"{r:>14}" for r in ROLES))
            for e in envs:
                cells = []
                for r in ROLES:
                    xs = [x for x in rows if x["role"] == r and x["base"] == e]
                    if r == "unchanged":
                        k = sum(bool(x.get("unchanged_kept_v1_t09") and x.get("unchanged_kept_v1")) for x in xs)
                    else:
                        k = sum(bool(x.get("timely")) for x in xs)
                    cells.append(f"{k}/{len(xs)}")
                print(f"   {e:12}" + "".join(f"{c:>14}" for c in cells))
            print("   (timely repair in the turn-9 tree; unchanged: original value kept at turn 9 and at the end)")
            for treat in ("ind-notice", "dir-silent"):
                a = res[(study, name, treat)]
                label = "notice" if treat == "ind-notice" else "direct"
                print(f"   {label} vs indirect silent: {a['pairs']} fixture pairs, discordant "
                      f"{a['treat_only']} for {label} : {a['silent_only']} for silent")
                for e, n, ks, kt in a["env_rows"]:
                    print(f"      {e:12} pairs {n:2}  silent {ks}/{n}  {label} {kt}/{n}")
                print(f"      exact McNemar, fixture as unit (as printed in the paper): p = {a['mcnemar_p']:.2g}")
                print(f"      post hoc sensitivity, exact test stratified by environment: p = {a['stratified_p']:.2g}")
                print(f"      post hoc sensitivity, sign test over environments: {a['env_for']} for {label}, "
                      f"{a['env_against']} against, {a['env_ties']} tied, p = {a['sign_p']:.3g}")
            print()


if __name__ == "__main__":
    main()
