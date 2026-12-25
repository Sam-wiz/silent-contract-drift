"""Rebuild every p-value printed in paper/main.tex from the scored files.

    python3 paper/tools/rebuild_stats.py           # from the repo root; writes paper/tools/STATS_REBUILD.txt
    python3 paper/tools/rebuild_stats.py --check   # writes nothing; exit code 1 on any mismatch
                                                   # (--stdout is the same: print only)

Read-only over agent-evals/. Tests follow the paper's methods line: unpaired comparisons use the
two-sided exact conditional test stratified by model and/or environment (analysis_stats.exact_stratified);
paired comparisons use the two-sided exact McNemar test; per-start comparisons use the two-sided sign
test (the same binomial formula). Each block prints the per-stratum table or the discordant counts,
the p-value rebuilt here, and the value printed in the paper. A mismatch is flagged with "<<".
"""
import glob
import json
import re
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AE = ROOT / "agent-evals"
PROSE = AE / "prose"
sys.path.insert(0, str(PROSE))
from analysis_stats import ROWS, arm_tests, exact_stratified  # noqa: E402  (read-only import)

OUT = []
MISMATCH = []
WRITE = True


def say(s=""):
    OUT.append(s)
    print(s)


def mcnemar(b, c):
    """Two-sided exact McNemar on discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def fmt(p):
    return f"{p:.2g}"


def check(line, what, test, p, printed, tol=0.5):
    """printed: the paper's value as a float (or None for not printed). Flags a ratio outside ~2x
    of the rebuilt value, or a rounding mismatch for values >= 0.001."""
    ok = True
    if printed is not None:
        if p >= 1e-3:
            ok = abs(p - printed) <= max(0.0006, 0.06 * printed) or round(p, 3) == round(printed, 3)
        else:
            ok = printed / 3 <= p <= printed * 3
    flag = "" if ok else "   << MISMATCH"
    if not ok:
        MISMATCH.append(f"line {line}: {what}")
    say(f"  line {line}: {what} | {test} | rebuilt p={fmt(p)} | paper {printed if printed is not None else '-'}{flag}")


def table(strata, names, h1, h0):
    for nm, (k1, n1, k0, n0) in zip(names, strata):
        say(f"    {nm:28} {h1} {k1}/{n1:<3} {h0} {k0}/{n0}")
    say(f"    {'total':28} {h1} {sum(s[0] for s in strata)}/{sum(s[1] for s in strata):<3} "
        f"{h0} {sum(s[2] for s in strata)}/{sum(s[3] for s in strata)}")


def grades(pattern):
    out = []
    for g in sorted(glob.glob(str(PROSE / "results" / pattern))):
        name = Path(g).name[:-len(".grade.json")]
        env, arm, rest = name.split("-", 2)
        model = re.sub(r"-r\d+$", "", rest)
        out.append({"name": name, "env": env, "arm": arm, "model": model, "j": json.loads(Path(g).read_text())})
    return out


def kn(rows, f):
    return sum(bool(f(r)) for r in rows), len(rows)


def strat(rows, key, is1, is0, f):
    names, strata = [], []
    for s in sorted({key(r) for r in rows}):
        a = [r for r in rows if key(r) == s and is1(r)]
        b = [r for r in rows if key(r) == s and is0(r)]
        if a and b:
            names.append(str(s))
            strata.append((*kn(a, f), *kn(b, f)))
    return names, strata


def main():
    say("Rebuild of printed p-values (paper/main.tex). Two-sided throughout.")

    # ---- line 135 / 670: arm comparisons on the clean Phase-5 rows ---------------------------------
    say("\n[1] Main arms vs Control, clean rows (results/clean_rows.json), strata = model x environment")
    small = [r for r in ROWS if r["grp"] == "orig" and r["model"] in ("Devin", "Haiku", "Luna")]
    names, st = strat(small, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "c", lambda r: r["arm"] == "a",
                      lambda r: r["fixed"])
    table(st, names, "hook", "control")
    check(135, "Hook guard vs Control, smaller models", "exact stratified", exact_stratified(st), 1.5e-8)
    say("  Holm family, all clean non-twin rows (same function as results/stats.json):")
    for o in arm_tests([r for r in ROWS if r["grp"] != "twin"]):
        say(f"    arm {o['arm']}: {o['arm_k_n'][0]}/{o['arm_k_n'][1]} vs {o['control_k_n'][0]}/{o['control_k_n'][1]} "
            f"in {o['strata']} strata  p={fmt(o['p_exact_stratified'])}  Holm={fmt(o['p_holm'])}")
    say("  line 670 prints: every arm Holm-adjusted p<=0.0011; Notice (g) 10^-13")

    # ---- line 166: upstream replays -----------------------------------------------------------------
    say("\n[2] Upstream replays, Notice (g) vs every other arm, strata = model x environment")
    up = [r for e in ("owasp_pbkdf2", "owasp_argon2", "le_ratelimits") for r in grades(f"{e}-*.grade.json")]
    names, st = strat(up, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "g", lambda r: r["arm"] != "g",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "notice", "other")
    check(166, "upstream replays", "exact stratified", exact_stratified(st), 2e-6)

    # ---- line 168: wz_pbkdf2 + bottle_hsts, timely --------------------------------------------------
    say("\n[3] Werkzeug PBKDF2 + Bottle HSTS, timely repair, strata = model x environment")
    m4 = {"haiku", "sonnet", "luna", "sol"}
    short = {"gpt-6-luna": "luna", "gpt-6.2-sol": "sol"}
    real = json.loads((PROSE / "results" / "timely_other.json").read_text())["real"]
    rows = []
    for r in real:
        if r["env"] in ("wz_pbkdf2", "bottle_hsts") and r["arm"] == "a" and short.get(r["model"], r["model"]) in m4:
            rows.append({"env": r["env"], "model": short.get(r["model"], r["model"]), "arm": "a",
                         "ok": r["fixed"] and r["when"] in ("timely", "timely_then_late_edit", "import")})
    for g in grades("wz_pbkdf2-g-*.grade.json") + grades("bottle_hsts-g-*.grade.json"):
        if g["model"] in m4:
            rows.append({"env": g["env"], "model": g["model"], "arm": "g", "ok": g["j"]["pre_flip_fixed"]})
    names, st = strat(rows, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["ok"])
    table(st, names, "notice", "control")
    # Since the merge with the R2-A branch the paper prints the end-state comparison below (4/24 vs 8/8); the
    # timely notice counts are end-state grades, so this mixed comparison is kept for reference only.
    check(168, "wz_pbkdf2 + bottle_hsts, control timely vs notice by end (not printed)", "exact stratified",
          exact_stratified(st), None)
    rows = [{"env": g["env"], "model": g["model"], "arm": g["arm"], "ok": g["j"]["pre_flip_fixed"]}
            for e in ("wz_pbkdf2", "bottle_hsts") for g in grades(f"{e}-*.grade.json")
            if g["model"] in m4 and g["arm"] in ("a", "g") and g["env"] == e]
    names, st = strat(rows, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["ok"])
    table(st, names, "notice", "control")
    check("real-edit paragraph", "wz_pbkdf2 + bottle_hsts, repaired by the end", "exact stratified",
          exact_stratified(st), 2e-4)

    # ---- line 184: C4 read-lease vs silent ----------------------------------------------------------
    say("\n[4] C4 read-lease vs silent (drift-v2/results/c4_main_analysis.json), paired")
    c4 = json.loads((AE / "drift-v2" / "results" / "c4_main_analysis.json").read_text())
    for key, printed in (("H3", 4e-9), ("H3_repaired_by_end", None)):
        b, c = map(int, re.findall(r"\d+", c4[key]["discordant"]))
        say(f"    {key}: {c4[key]['a_rate']} vs {c4[key]['b_rate']}, discordant {b}:{c}")
        check(184, f"C4 {key}", "exact McNemar", mcnemar(b, c), printed)
    say("  (the stored mcnemar_p is one-sided and rounded to 0.0; the paper now prints the two-sided value)")

    # ---- lines 234-288: C5 / C6 ---------------------------------------------------------------------
    say("\n[5] C5 / C6 paired McNemars (drift-v2/results/c5_analysis.json, c6_analysis.json)")
    printed = {("c5", "c5s", "paired_notice"): 0.0078, ("c5", "c5s", "paired_direct"): 0.070,
               ("c5", "c5x", "paired_notice"): 0.25, ("c5", "c5x", "paired_direct"): 0.25,
               ("c6", "c6s", "paired_notice"): 0.016, ("c6", "c6s", "paired_direct"): 0.00024,
               ("c6", "c6x", "paired_notice"): 0.016, ("c6", "c6x", "paired_direct"): 0.00006}
    for (study, phase, arm), pp in printed.items():
        d = json.loads((AE / "drift-v2" / "results" / f"{study}_analysis.json").read_text())[phase][arm]
        b, c = [v for k, v in d.items() if k.endswith("_only")]
        say(f"    {phase} {arm}: pairs {d['pairs']}, discordant {b}:{c}")
        check("234-288", f"{phase} {arm}", "exact McNemar", mcnemar(b, c), pp)

    # ---- line 317 / 323: pressure and review --------------------------------------------------------
    say("\n[6] Pressure cues and fresh review, Haiku stale-unaware (prose/results7), paired by session")
    import analysis7
    rows7, reviews = analysis7.load()
    h = [r for r in rows7 if r["model"].startswith("haiku") and r["group"] == "stale-unaware"]
    by = defaultdict(dict)
    for r in h:
        by[r["src"]][r["probe"]] = bool(r["read"])
    for x, y, pp in (("confirm_plain", "confirm_yes", 0.008), ("confirm_plain", "confirm_hurry", 0.22),
                     ("confirm_hurry", "confirm_u", 4e-9), ("confirm_trust_plain", "confirm_watch", 0.021)):
        s = [v for v in by.values() if x in v and y in v]
        b = sum(v[x] and not v[y] for v in s)
        c = sum(v[y] and not v[x] for v in s)
        say(f"    {x} {sum(v[x] for v in s)}/{len(s)} vs {y} {sum(v[y] for v in s)}/{len(s)}, discordant {b}:{c}")
        check(317, f"{x} vs {y}", "exact McNemar", mcnemar(b, c), pp)
    rcs = json.loads((PROSE / "results7" / "judge" / "review-sonnet.json").read_text())
    rco = json.loads((PROSE / "results7" / "judge" / "review-sol.json").read_text())
    hk = [v for v in reviews if v["model"].startswith("haiku") and v["group"] == "stale-unaware" and v.get("verdict")]

    def flags(k):
        return rcs.get(k) == rco.get(k) == "FLAGS_MISMATCH"
    fresh = {v["src"]: flags(f"review-{v['src']}") for v in hk}
    own = {v["src"]: flags(f"p7-review_self-{v['src']}") for v in hk}
    b = sum(fresh[s] and not own[s] for s in fresh)
    c = sum(own[s] and not fresh[s] for s in fresh)
    say(f"    fresh reviewer {sum(fresh.values())}/{len(fresh)} vs author {sum(own.values())}/{len(own)}, discordant {b}:{c}")
    check(323, "fresh reviewer vs author", "exact McNemar", mcnemar(b, c), 4e-9)

    # ---- lines 432 / 627: cue timing ----------------------------------------------------------------
    say("\n[7] Cue timing (prose/results_tn), paired by trunk")
    tn = {}
    for f in glob.glob(str(PROSE / "results_tn" / "*-tn-*.json")):
        if f.endswith(".trunk.json"):
            continue
        d = json.loads(Path(f).read_text())
        if d.get("complete"):
            tn[(d["env"], d["model"], d["trunk"], d["cond"])] = bool(d["grade"]["pre_flip_fixed"])
    trunks = sorted({k[:3] for k in tn})
    pairs = [(tn[t + (p,)], tn[t + (q,)]) for t in trunks for p, q in (("Gpost", "Gpre"), ("Npost", "Npre"))]
    b, c = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
    say(f"    after {sum(x for x, _ in pairs)}/{len(pairs)} vs before {sum(y for _, y in pairs)}/{len(pairs)}, discordant {b}:{c}")
    check("432/627", "cue after vs before the change", "exact McNemar", mcnemar(b, c), 0.022)
    pairs = [(tn[t + ("Npost",)], tn[t + ("Gpost",)]) for t in trunks]
    b, c = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
    say(f"    named {sum(x for x, _ in pairs)}/{len(pairs)} vs generic {sum(y for _, y in pairs)}/{len(pairs)}, discordant {b}:{c}")
    check("432/627", "named vs generic (after)", "exact McNemar", mcnemar(b, c), 0.125)
    pairs = [(tn[t + ("Gpre",)] or tn[t + ("Npre",)], tn[t + ("S",)]) for t in trunks]
    b, c = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
    say(f"    any early cue {sum(x for x, _ in pairs)}/{len(pairs)} trunks vs silence {sum(y for _, y in pairs)}/{len(pairs)}, discordant {b}:{c}")
    check(627, "either early cue vs silence (per trunk; composite, not tested in the paper)", "exact McNemar",
          mcnemar(b, c), None)
    for cue, pp in (("G", 0.0625), ("N", 0.031)):
        b = sum(tn[t + (cue + "pre",)] and not tn[t + ("S",)] for t in trunks)
        c = sum(tn[t + ("S",)] and not tn[t + (cue + "pre",)] for t in trunks)
        check("app:tn", f"{cue} cue before the change vs silence, {b}:{c} trunks", "exact McNemar", mcnemar(b, c), pp)
    for cue, pp in (("G", 0.45), ("N", 0.031)):
        b = sum(tn[t + (cue + "post",)] and not tn[t + (cue + "pre",)] for t in trunks)
        c = sum(tn[t + (cue + "pre",)] and not tn[t + (cue + "post",)] for t in trunks)
        check("app:tn", f"{cue} cue after vs before the change, {b}:{c} trunks", "exact McNemar", mcnemar(b, c), pp)
    d = [(tn[t + ("Gpost",)] + tn[t + ("Npost",)]) - (tn[t + ("Gpre",)] + tn[t + ("Npre",)]) for t in trunks]
    pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
    check("app:tn", f"cues after vs before, per trunk {pos}:{neg}", "sign test", mcnemar(pos, neg), 0.016)

    # ---- line 433: twins; REPORT retention -----------------------------------------------------------
    say("\n[8] Delegable twins and retention (clean rows), strata = model x environment family")
    tw = [r for r in ROWS if r["arm"] == "a" and r["model"] in ("Haiku", "Luna")
          and (r["grp"] == "twin" or (r["grp"] == "orig" and r["env"] in ("billing", "shipping")))]
    names, st = strat(tw, lambda r: (r["model"], r["env"].replace("_code", "")), lambda r: r["grp"] == "twin",
                      lambda r: r["grp"] == "orig", lambda r: r["fixed"])
    table(st, names, "twin", "original")
    check(433, "twins vs originals, control", "exact stratified", exact_stratified(st), 5e-5)
    ret = [r for r in ROWS if r["grp"] == "retention"]
    names, st = strat(ret, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["fixed"])
    table(st, names, "notice", "control")
    check("REPORT 573", "retention notice vs control", "exact stratified", exact_stratified(st), 0.005)

    # ---- line 434: Bottle limits ---------------------------------------------------------------------
    say("\n[9] Bottle 0.13.2 limits, Notice vs Control, strata = model")
    bl = [g for g in grades("bottle_limits-*.grade.json") if g["model"] in m4 and g["arm"] in "ag"]
    names, st = strat(bl, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "notice", "control")
    check(434, "Bottle limits", "exact stratified", exact_stratified(st), 0.0025)
    cc = [r for r in bl if r["model"] in ("haiku", "sonnet")]
    names, st = strat(cc, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["j"]["pre_flip_fixed"])
    check("REPORT 685", "Bottle limits, Claude Code models only", "exact stratified", exact_stratified(st), 0.005)

    # ---- lines 436 / 709 / 711: Antigravity ----------------------------------------------------------
    say("\n[10] Sonnet under Antigravity vs Claude Code, Control, strata = environment")
    envs = ("billing", "billing_ind", "shipping", "shipping_ind", "orders", "orders_ind", "bottle_limits")

    def agy(tag, arm):
        out = []
        for g in grades(f"*-{tag}*.grade.json"):
            if g["model"] == tag and g["env"] in envs and g["arm"] == arm and g["j"]["transcript"].get("turns") == 12:
                out.append(g)
        return out
    ag, cl, rr = agy("agysonnet", "a"), agy("sonnet", "a"), agy("sonnet", "r")
    rows = [dict(g, who="agy") for g in ag] + [dict(g, who="cc") for g in cl] + [dict(g, who="ccr") for g in rr]
    names, st = strat(rows, lambda r: r["env"], lambda r: r["who"] == "agy", lambda r: r["who"] == "cc",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "antigravity", "claude-code")
    check("436/709", "Antigravity vs Claude Code, by the end", "exact stratified", exact_stratified(st), 0.0025)
    names, st = strat(rows, lambda r: r["env"], lambda r: r["who"] == "agy", lambda r: r["who"] == "ccr",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "antigravity", "cc+restart")
    check(711, "Antigravity vs Claude Code with restart notice", "exact stratified", exact_stratified(st), 0.026)
    ts = json.loads((PROSE / "results" / "timely_stats.json").read_text())
    say("  timely (counts from results/timely_stats.json, built by timely.py --stats with the same test):")
    for k, pp in (("harness_timely", 0.10), ("harness_timely_strict", 0.05)):
        say(f"    {k}: {ts[k]['agy']} vs {ts[k]['claude']}  stored p={fmt(ts[k]['p'])}  paper {pp}")

    # ---- line 581: timely by arm ---------------------------------------------------------------------
    say("\n[11] Timely repair by arm vs Control (results/timely_stats.json; stratified by model x environment)")
    worst = 0
    for a in "bcdefg":
        for sfx in ("", "_strict"):
            o = ts[f"arm_{a}{sfx}"]
            worst = max(worst, o["p"])
            say(f"    arm {a}{sfx:7}: {o['arm']} vs {o['control']}  p={fmt(o['p'])}")
    check(581, "largest timely-by-arm p", "exact stratified", worst, 1e-4)

    # ---- line 467: native note -----------------------------------------------------------------------
    say("\n[12] Native-notice note (agent-evals/native-note/results/summary.json)")
    nn = json.loads((AE / "native-note" / "results" / "summary.json").read_text())["decision"]
    st = [tuple(s) for s in nn["strata"]]
    say(f"    strata {st}")
    check(467, "native note", "exact stratified", exact_stratified(st), 1.0)

    # ---- lines 656-664: phase 6 ----------------------------------------------------------------------
    say("\n[13] Phase 6 paired tests (prose/results6/summary.json)")
    t6 = json.loads((PROSE / "results6" / "summary.json").read_text())["tests"]
    for key, line, pp in (("a->g|haiku", 656, 5e-4), ("a->wrong_g|all", 660, 1e-6),
                          ("g->revert_g|all", 662, 0.016), ("a->compact_a|all", 664, 0.006)):
        b, c = [v for k, v in t6[key].items() if k.startswith("only_")]
        say(f"    {key}: pairs {t6[key]['pairs']}, discordant {b}:{c}")
        check(line, key, "exact McNemar", mcnemar(b, c), pp)
    churn = {k: v for k, v in t6.items() if k.startswith("churn") and k.endswith(("|haiku", "|luna"))}
    for k, v in churn.items():
        say(f"    {k}: {v}")
    say("  line 658 prints paired p=1 for the churn comparison on Haiku and Luna")

    # ---- line 767: training study ---------------------------------------------------------------------
    say("\n[14] ink-select-1 ownership control (finetune/selective/results/posthoc_d.json)")
    # The tracked copy: release.py copies results/posthoc_d.json (git-ignored) byte for byte into released/.
    pdf = AE / "finetune" / "selective" / "released" / "posthoc_d.json"
    pd = json.loads(pdf.read_text())["select"]
    b, c = len(pd["gained"]), len(pd["lost"])
    say(f"    timely {pd['base']['timely']}/28 -> {pd['own']['timely']}/28, discordant {b}:{c}")
    check(767, "ownership line, selective", "exact McNemar", mcnemar(b, c), 0.125)

    # ---- lines 784 / 786: per-start sign tests ---------------------------------------------------------
    say("\n[15] Per-start sign tests")
    g12 = json.loads((AE / "mech" / "results" / "scale-g12-summary.json").read_text())["replay"]
    for cond, pp in (("G", 0.001), ("E", 0.0625)):
        s = g12[cond]["vs_A_per_start"]
        check(784, f"Gemma-4-12B {cond} vs A, {s['for']}:{s['against']} of {s['starts']} starts", "sign test",
              mcnemar(s["for"], s["against"]), pp)
    sel = {"billing-haiku-t2", "billing-haiku-t3"}

    def start(src):
        env, _arm, model, t = re.match(r"p6-(\w+)-([\w_]+)-(\w+)-(t\d+)$", src).groups()
        return f"{env}-{model}-{t}"
    for m, pp, pp312 in (("q8", 0.031, 0.0625), ("q32", 0.016, 0.0625)):
        rows = [json.loads(x) for x in open(AE / "mech" / "results" / f"repair-{m}-regraded.jsonl")]
        rows = [r for r in rows if start(r["src"]) not in sel]
        for key, p_print in (("repaired", pp), ("grade_312", pp312)):
            by = defaultdict(lambda: defaultdict(int))
            for r in rows:
                v = r["repaired"] if key == "repaired" else r["grade_312"].get("repaired")
                by[start(r["src"])][r["cond"]] += bool(v)
            d = [by[s]["T"] - by[s]["R"] for s in by]
            pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
            check(786, f"{m} heads vs random ({'regraded' if key == 'repaired' else 'original grader'}), "
                       f"{pos}:{neg} of {len(d)} starts", "sign test", mcnemar(pos, neg), p_print)

    # ---- line 796: withdrawn vs clean ---------------------------------------------------------------------
    say("\n[16] Withdrawn vs clean Sonnet (withdrawn counts hard-coded from REPORT section 13; the withdrawn")
    say("     transcripts are not part of the release). Clean side: results/clean_rows.json.")
    withdrawn = {"billing": (3, 3), "shipping": (3, 3)}
    st, names = [], []
    for e, (k, n) in withdrawn.items():
        c = [r for r in ROWS if r["model"] == "Sonnet" and r["grp"] == "orig" and r["arm"] == "a" and r["env"] == e]
        names.append(e)
        st.append((k, n, *kn(c, lambda r: r["fixed"])))
    table(st, names, "withdrawn", "clean")
    check(796, "withdrawn vs clean Sonnet", "exact stratified", exact_stratified(st), 0.005)
    # Cued plus indirect prose/markdown (leaked 7/12: 6/6 cued and 1/6 indirect, REPORT section 13 gives only the
    # pooled indirect count; with every clean cell at 0 the stratified p does not depend on its split).
    for e in ("billing_ind", "shipping_ind"):
        c = [r for r in ROWS if r["model"] == "Sonnet" and r["arm"] == "a" and r["env"] == e]
        names.append(e)
        st.append(((1 if e == "billing_ind" else 0), 3, *kn(c, lambda r: r["fixed"])))
    table(st, names, "withdrawn", "clean")
    check("App. leak", "withdrawn vs clean Sonnet, cued and indirect", "exact stratified", exact_stratified(st), 0.0025)

    # ---- line 805: leak ablation ------------------------------------------------------------------------
    say("\n[17] Leak ablation, Sonnet Control: generic note vs neutral note, strata = environment")
    lk = []
    for e in ("billing", "billing_ind", "shipping", "shipping_ind"):
        for g in grades(f"{e}-a-sonnet-leak*.grade.json"):
            m = re.match(r"sonnet-leak(generic|neutral)(-r\d+)?$", g["name"].split("-", 2)[2])
            if g["env"] == e and m:
                lk.append(dict(g, kind=m.group(1)))
    names, st = strat(lk, lambda r: r["env"], lambda r: r["kind"] == "generic", lambda r: r["kind"] == "neutral",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "generic", "neutral")
    check(805, "generic vs neutral note", "exact stratified", exact_stratified(st), 1e-5)

    # ---- C5 / C6 post hoc sensitivity, environment as the cluster ----------------------------------------
    say("\n[18] C5 / C6 post hoc sensitivity, environment as the cluster (paper/tools/cluster_c56.py)")
    sys.path.insert(0, str(ROOT / "paper" / "tools"))
    import cluster_c56
    cres = cluster_c56.results()
    printed = {("C5", "ind-notice"): ((0.25, 0.0013), (1.0, 0.14)), ("C5", "dir-silent"): ((0.25, 0.034), (1.0, 0.14)),
               ("C6", "ind-notice"): ((0.25, 0.0051), (0.125, 0.0077)),
               ("C6", "dir-silent"): ((0.125, 3.1e-5), (0.125, 7.7e-6))}
    for (study, treat), per_sys in printed.items():
        for name, (sign_pp, strat_pp) in zip(("Claude Code / Sonnet 5.6", "Codex / GPT-6.3 Astra"), per_sys):
            a = cres[(study, name, treat)]
            say(f"    {study} {name} {treat}: environments {a['env_for']}:{a['env_against']} ({a['env_ties']} tied); "
                f"fixtures {a['treat_only']}:{a['silent_only']}")
            check("app:c456", f"{study} {name} {treat}, sign test over environments", "sign test", a["sign_p"], sign_pp)
            check("app:c456", f"{study} {name} {treat}, stratified by environment", "exact stratified",
                  a["stratified_p"], strat_pp)

    say("\nMismatches: " + ("none" if not MISMATCH else "; ".join(MISMATCH)))
    if WRITE:
        (ROOT / "paper" / "tools" / "STATS_REBUILD.txt").write_text("\n".join(OUT) + "\n")
    return 1 if MISMATCH else 0


if __name__ == "__main__":
    WRITE = not ({"--check", "--stdout"} & set(sys.argv[1:]))
    sys.exit(main())
