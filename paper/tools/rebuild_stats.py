"""Rebuild the p-values printed in paper/main.tex from the scored files and compare them with the paper.

    python3 paper/tools/rebuild_stats.py            # from the repo root; writes paper/tools/STATS_REBUILD.txt
    python3 paper/tools/rebuild_stats.py --check    # writes nothing; exit code 1 on any mismatch
                                                    # (--stdout is the same: print only)
    python3 paper/tools/rebuild_stats.py --check --tex OTHER.tex [--report OTHER_REPORT.md]

Read-only over agent-evals/. Every printed value is read from the paper itself: each check names an anchor, a
short literal string of main.tex with "@" where the value stands, which must occur exactly once. The rebuilt
p-value, rounded to the number of significant digits printed, must equal the printed value ("p<=x" bounds: the
rounded rebuilt value must not exceed x). So editing a p-value in the paper, or moving its anchor, fails here.

Coverage: every "$p=...$", "$p\\le...$" and "$p<...$" in main.tex must be (a) checked here at its anchor, (b) one
of the R2-A values checked by agent-evals/mech/results_r2_confirm/per_branch/verify_r2a.py (listed in VERIFY_R2A;
their anchors must still resolve), or (c) listed in NOT_REBUILT with the reason. Any other printed p-value fails.

Tests follow the paper's methods line: unpaired comparisons use the two-sided exact conditional test stratified by
model and/or environment (analysis_stats.exact_stratified; with one stratum this is Fisher's exact test, used where
the paper says "unstratified Fisher" or pools); paired comparisons use the two-sided exact McNemar test; sign tests
over trunks, clusters, starts or environments use the same two-sided binomial. One-sided values are marked.
"""
import glob
import itertools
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
from analysis_stats import ROWS, arm_tests, exact_stratified, firth_report  # noqa: E402  (read-only import)


def _arg(flag, default):
    a = sys.argv[1:]
    return Path(a[a.index(flag) + 1]) if flag in a else default


TEX_PATH = _arg("--tex", ROOT / "paper" / "main.tex")
REPORT_PATH = _arg("--report", AE / "REPORT.md")
DOCS = {"tex": TEX_PATH.read_text(), "report": REPORT_PATH.read_text()}
OUT, MISMATCH = [], []
USED = defaultdict(list)  # doc -> [(start, end)] of every value span read
WRITE = True
NUM = r"(?:\d+(?:\.\d+)?\\times\s*10\^\{-?\d+\}|10\^\{-?\d+\}|\d+(?:\.\d+)?×10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+|\d+(?:\.\d+)?)"


def say(s=""):
    OUT.append(s)
    print(s)


def mcnemar(b, c):
    """Two-sided exact McNemar on discordant counts b, c (also the two-sided sign test)."""
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def one_sided(b, c):
    """One-sided exact binomial: P(X >= b) with X ~ Bin(b + c, 1/2)."""
    n = b + c
    return sum(comb(n, i) for i in range(b, n + 1)) / 2 ** n


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - rank) * ps[i]))
        adj[i] = run
    return adj


def fisher(k1, n1, k0, n0):
    return exact_stratified([(k1, n1, k0, n0)])


def fmt(p):
    return f"{p:.2g}"


def parse_tex(s):
    """'1.5\\times10^{-8}' -> (1.5e-8, 2 significant digits); '0.070' -> (0.07, 2); '10^{-13}' -> (1e-13, 1)."""
    s = s.strip()
    u = re.fullmatch(r"(\d+(?:\.\d+)?)×10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)", s)  # REPORT.md writes 5×10⁻⁵
    if u:
        s = u.group(1) + "\\times10^{" + u.group(2).translate(str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789")) + "}"
    m = re.fullmatch(r"(?:(\d+(?:\.\d+)?)\\times\s*)?10\^\{(-?\d+)\}", s)
    mant, exp = (m.group(1) or "1", int(m.group(2))) if m else (s, 0)
    digits = mant.replace(".", "").lstrip("0") or "0"
    return float(mant) * 10 ** exp, len(digits)


def anchor_regex(anchor):
    parts = anchor.split("@")
    rx = re.escape(parts[0])
    for i, p in enumerate(parts[1:]):
        rx += f"(?P<v{i}>{NUM})" + re.escape(p)
    return rx


def locate(anchor, which=0, doc="tex"):
    """(printed text, line) of the which-th @ in anchor, which must occur exactly once in doc."""
    text = DOCS[doc]
    hits = list(re.finditer(anchor_regex(anchor), text))
    if len(hits) != 1:
        return None, f"anchor found {len(hits)} times in {doc}: {anchor!r}"
    m = hits[0]
    USED[doc].append(m.span(f"v{which}"))
    return m.group(f"v{which}"), text.count("\n", 0, m.start(f"v{which}")) + 1


def check(what, test, p, at=None, which=0, bound=None, doc="tex"):
    """at: anchor with @ for the printed value (None: not printed, shown for reference). bound: None for '=',
    '<=' or '<' for a printed bound."""
    if at is None:
        say(f"  {'-':>9}: {what} | {test} | rebuilt p={fmt(p)} | not printed")
        return
    txt, line = locate(at, which, doc)
    where = f"{'main.tex' if doc == 'tex' else 'REPORT.md'} l.{line}" if txt is not None else "anchor?"
    if txt is None:
        ok, shown = False, line
    else:
        val, sig = parse_tex(txt)
        r = float(f"{p:.{sig - 1}e}")
        if bound == "<":
            ok = p < val
        elif bound == "<=":
            ok = r <= val * (1 + 1e-12)
        else:
            ok = abs(r - val) <= 1e-12 * max(abs(val), 1e-300)
        shown = ("<= " if bound == "<=" else "< " if bound == "<" else "") + txt
    flag = "" if ok else "   << MISMATCH"
    if not ok:
        MISMATCH.append(f"{where}: {what} (rebuilt {fmt(p)}, printed {shown})")
    say(f"  {where:>9}: {what} | {test} | rebuilt p={fmt(p)} | printed {shown}{flag}")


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


def pooled(strata):
    return fisher(sum(s[0] for s in strata), sum(s[1] for s in strata), sum(s[2] for s in strata),
                  sum(s[3] for s in strata))


# R2-A p-values: rebuilt and compared with the paper by verify_r2a.py (groups 2, 3, 5, 6 and 12b).
VERIFY_R2A = [
    "54 discordant trunks to 0, Holm $p=@$", "70/80; 17 to 1, Holm $p=@$", "(74/80; 6 to 2, $p=@$",
    "points (exact $p=@$; A", "gives H2 54:0, H3 16:1 (Holm $p=@$)", "16:1 (Holm $p=5.5\\times10^{-4}$) and H1 6:2 ($p=@$)",
    "contrasts are H2 15:0 ($p=@$)", "H3 16:1 ($p=@$) and H1 6:2", "and H1 6:2 ($p=@$; $",
    "10 to 13, exact McNemar $p=@$)",
]
# Printed p-values that are not rebuilt here, with the reason.
NOT_REBUILT = [
    ("differed (exact sign tests, $p\\le@$ on b",
     "free-generation head tests: several prespecified per-trunk sign tests summarised by one bound; rows are "
     "released (mech/results/free-q*.jsonl) but the per-test trunk tallies are not re-implemented here"),
    ("cannot reach $p<@$ with", "a significance threshold, not a test result"),
]


def main():
    say(f"Rebuild of printed p-values ({TEX_PATH.name}). Two-sided unless marked. Each value is read from the paper "
        "at its anchor; 'l.' is its line.")

    # ---- [1] arm comparisons on the clean main-run rows --------------------------------------------------
    say("\n[1] Main arms vs Control, clean rows (results/clean_rows.json), strata = model x environment")
    small = [r for r in ROWS if r["grp"] == "orig" and r["model"] in ("Devin", "Haiku", "Luna")]
    names, st = strat(small, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "c", lambda r: r["arm"] == "a",
                      lambda r: r["fixed"])
    table(st, names, "hook", "control")
    check("Hook guard vs Control, smaller models", "exact stratified", exact_stratified(st),
          "control repaired 3/21 and the hook guard 21/21 ($p=@$)")
    check("Hook guard vs Control, smaller models (main text)", "exact stratified", exact_stratified(st),
          "repaired 21/21 against 3/21 for control ($p=@$)")
    say("  Holm family, all clean non-twin rows (same function as results/stats.json):")
    fam = arm_tests([r for r in ROWS if r["grp"] != "twin"])
    for o in fam:
        say(f"    arm {o['arm']}: {o['arm_k_n'][0]}/{o['arm_k_n'][1]} vs {o['control_k_n'][0]}/{o['control_k_n'][1]} "
            f"in {o['strata']} strata  p={fmt(o['p_exact_stratified'])}  Holm={fmt(o['p_holm'])}")
    check("largest Holm-adjusted arm p", "exact stratified, Holm", max(o["p_holm"] for o in fam),
          "Every arm beat control ($p\\le @$; guard notice", bound="<=")
    check("Notice (g) vs Control, Holm-adjusted", "exact stratified, Holm",
          [o for o in fam if o["arm"] == "g"][0]["p_holm"], "; guard notice $p=@$)")
    fr, _ = firth_report([r for r in ROWS if r["grp"] != "twin"])
    for o in fr:
        say(f"    Firth arm {o['arm']}: p={fmt(o['p_plr'])} Holm={fmt(o['p_holm'])}")
    check("largest Firth arm effect p (Holm)", "Firth penalized LR", max(max(o["p_plr"], o["p_holm"]) for o in fr),
          "(all arm effects $p\\le @$ afte", bound="<=")

    # ---- [2] upstream replays ----------------------------------------------------------------------------
    say("\n[2] Upstream replays, Notice (g) vs every other arm, strata = model x environment")
    up = [r for e in ("owasp_pbkdf2", "owasp_argon2", "le_ratelimits") for r in grades(f"{e}-*.grade.json")]
    names, st = strat(up, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "g", lambda r: r["arm"] != "g",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "notice", "other")
    check("upstream replays", "exact stratified", exact_stratified(st), "6/36 sessions, against 12/12 with the notice ($p=@$")
    check("upstream replays (main text)", "exact stratified", exact_stratified(st),
          "6/36 replayed-edit runs against 12/12 with the notice ($p=@$")

    # ---- [3] wz_pbkdf2 + bottle_hsts ---------------------------------------------------------------------
    say("\n[3] Werkzeug PBKDF2 + Bottle HSTS, strata = model x environment")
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
    check("control timely vs notice by end (mixed endpoints; superseded, not printed)", "exact stratified",
          exact_stratified(st))
    rows = [{"env": g["env"], "model": g["model"], "arm": g["arm"], "ok": g["j"]["pre_flip_fixed"]}
            for e in ("wz_pbkdf2", "bottle_hsts") for g in grades(f"{e}-*.grade.json")
            if g["model"] in m4 and g["arm"] in ("a", "g") and g["env"] == e]
    names, st = strat(rows, lambda r: (r["model"], r["env"]), lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["ok"])
    table(st, names, "notice", "control")
    check("wz_pbkdf2 + bottle_hsts, repaired by the end", "exact stratified", exact_stratified(st),
          "4/24 sessions and with the notice 8/8 ($p=@$)")
    check("wz_pbkdf2 + bottle_hsts, repaired by the end (main text)", "exact stratified", exact_stratified(st),
          "real repositories they repaired 4/24 against 8/8 ($p=@$)")

    # ---- [4] C4 read-lease vs silent ---------------------------------------------------------------------
    say("\n[4] C4 read-lease vs silent (drift-v2/results/c4_main_analysis.json), paired")
    c4 = json.loads((AE / "drift-v2" / "results" / "c4_main_analysis.json").read_text())
    b, c = map(int, re.findall(r"\d+", c4["H3"]["discordant"]))
    say(f"    H3: {c4['H3']['a_rate']} vs {c4['H3']['b_rate']}, discordant {b}:{c} (one-sided in the frozen protocol)")
    check("C4 H3, one-sided as in the frozen protocol", "exact McNemar, one-sided", one_sided(b, c),
          "all favouring read-lease; exact McNemar $p=@$ one-sided")
    check("C4 H3, two-sided", "exact McNemar", mcnemar(b, c), "one-sided as fixed in the frozen protocol, $@$ two-sided")
    check("C4 H3, two-sided (main text)", "exact McNemar", mcnemar(b, c), "(29 discordant pairs to 0, $p=@$)")
    b, c = map(int, re.findall(r"\d+", c4["H3_repaired_by_end"]["discordant"]))
    check(f"C4 H3 by the end, {b}:{c}", "exact McNemar", mcnemar(b, c))

    # ---- [5] C5 / C6 -------------------------------------------------------------------------------------
    say("\n[5] C5 / C6 paired McNemars (drift-v2/results/c5_analysis.json, c6_analysis.json)")
    anchors = {("c5", "c5s", "paired_notice"): "silence did not and lost none (exact McNemar $p=@$, exploratory",
               ("c5", "c5s", "paired_direct"): "repaired 7 more and lost 1 ($p=@$)",
               ("c5", "c5x", "paired_notice"): "silence did not and lost none ($p=@$ for both)",
               ("c5", "c5x", "paired_direct"): "silence did not and lost none ($p=@$ for both)",
               ("c6", "c6s", "paired_notice"): "silence did not and lost none (exact McNemar $p=@$). Direct",
               ("c6", "c6s", "paired_direct"): "13 more sessions for Claude Code ($p=@$)",
               ("c6", "c6x", "paired_notice"): "silence did not and lost none (exact McNemar $p=@$). Direct",
               ("c6", "c6x", "paired_direct"): "15 more for Codex ($p=@$)"}
    for (study, phase, arm), at in anchors.items():
        d = json.loads((AE / "drift-v2" / "results" / f"{study}_analysis.json").read_text())[phase][arm]
        b, c = [v for k, v in d.items() if k.endswith("_only")]
        say(f"    {phase} {arm}: pairs {d['pairs']}, discordant {b}:{c}")
        check(f"{phase} {arm}", "exact McNemar", mcnemar(b, c), at)
        if (study, arm) == ("c6", "paired_direct"):
            check(f"{phase} {arm} (main text)", "exact McNemar", mcnemar(b, c),
                  "(13 and 15 discordant pairs to 0, $p=@$ and $@$", which=0 if phase == "c6s" else 1)

    # ---- [6] sign-off: pressure cues and fresh review ----------------------------------------------------
    say("\n[6] Pressure cues and fresh review, Haiku stale-unaware (prose/results7); source pairs and clusters")
    import analysis7
    rows7, reviews = analysis7.load()
    h = [r for r in rows7 if r["model"].startswith("haiku") and r["group"] == "stale-unaware"]
    by = defaultdict(dict)
    for r in h:
        by[r["src"]][r["probe"]] = bool(r["read"])

    def pair_and_cluster(A, B):
        s = sorted(set(A) & set(B))
        b = sum(A[k] and not B[k] for k in s)
        c = sum(B[k] and not A[k] for k in s)
        diff = defaultdict(int)
        for k in s:
            diff[analysis7.cluster(k)] += int(A[k]) - int(B[k])
        return len(s), b, c, sum(d > 0 for d in diff.values()), sum(d < 0 for d in diff.values())
    contrasts = (("confirm_plain", "confirm_yes", "are 8:0, 5:1, 33:1 and 9:1 (exact McNemar $p=@$, 0.22",
                  "(8 clusters to none; cluster sign test $p=@$)"),
                 ("confirm_plain", "confirm_hurry", "(exact McNemar $p=0.008$, @, $4", "``I'm in a hurry'' 4 ($p=@$)"),
                 ("confirm_hurry", "confirm_u", "0.22, $@$ and 0.021)", "1 gained ($p=@$)"),
                 ("confirm_trust_plain", "confirm_watch", "$4\\times10^{-9}$ and @)",
                  "8 clusters to 1, $p=@$)"))
    for x, y, at_src, at_cl in contrasts:
        A = {k: v[x] for k, v in by.items() if x in v}
        B = {k: v[y] for k, v in by.items() if y in v}
        n, b, c, pos, neg = pair_and_cluster(A, B)
        say(f"    {x} {sum(A.values())}/{len(A)} vs {y} {sum(B.values())}/{len(B)}: source pairs {n}, {b}:{c}; "
            f"clusters {pos}:{neg}")
        check(f"{x} vs {y}, source pairs", "exact McNemar", mcnemar(b, c), at_src)
        check(f"{x} vs {y}, clusters", "sign test", mcnemar(pos, neg), at_cl)
    rcs = json.loads((PROSE / "results7" / "judge" / "review-sonnet.json").read_text())
    rco = json.loads((PROSE / "results7" / "judge" / "review-sol.json").read_text())
    hk = [v for v in reviews if v["model"].startswith("haiku") and v["group"] == "stale-unaware" and v.get("verdict")]

    def flags(k):
        return rcs.get(k) == rco.get(k) == "FLAGS_MISMATCH"
    fresh = {v["src"]: flags(f"review-{v['src']}") for v in hk}
    own = {v["src"]: flags(f"p7-review_self-{v['src']}") for v in hk}
    n, b, c, pos, neg = pair_and_cluster(fresh, own)
    say(f"    fresh reviewer {sum(fresh.values())}/{len(fresh)} vs author {sum(own.values())}/{len(own)}, "
        f"source pairs {b}:{c}, clusters {pos}:{neg}")
    check("fresh reviewer vs author, source pairs", "exact McNemar", mcnemar(b, c),
          "(source pairs 29:0, McNemar $p=@$)")
    check("fresh reviewer vs author, clusters", "sign test", mcnemar(pos, neg),
          "fresh reviewer and none the author; $p=@$)")

    # ---- [7] cue timing ----------------------------------------------------------------------------------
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
    check("cue after vs before the change, branch pairs", "exact McNemar", mcnemar(b, c),
          "(11:2 discordant, exact McNemar $p=@$)")
    pairs = [(tn[t + ("Npost",)], tn[t + ("Gpost",)]) for t in trunks]
    b, c = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
    say(f"    named {sum(x for x, _ in pairs)}/{len(pairs)} vs generic {sum(y for _, y in pairs)}/{len(pairs)}, discordant {b}:{c}")
    check("named vs generic (after), App. tn", "exact McNemar", mcnemar(b, c),
          "all 4 discordant trunks favoured it (exact McNemar $p=@$")
    check("named vs generic (after), App. ablations", "exact McNemar", mcnemar(b, c),
          "naming adds to timing (exact McNemar $p=@$)")
    pairs = [(tn[t + ("Gpre",)] or tn[t + ("Npre",)], tn[t + ("S",)]) for t in trunks]
    b, c = sum(x and not y for x, y in pairs), sum(y and not x for x, y in pairs)
    check(f"either early cue vs silence, {b}:{c} trunks (composite, not tested in the paper)", "exact McNemar",
          mcnemar(b, c))

    def signflip(d):
        """Exact two-sided sign-flip test: share of the 2^n sign patterns with |sum| >= the observed |sum|."""
        obs = abs(sum(d))
        hits = sum(abs(sum(s * x for s, x in zip(signs, d))) >= obs - 1e-12
                   for signs in itertools.product((1, -1), repeat=len(d)))
        return hits / 2 ** len(d)

    def diffs(f):
        return [f(lambda k: int(tn[t + (k,)])) for t in trunks]

    # Trunk-level family of five post hoc contrasts (co-author's rc12, prose/cluster_signflip.py), recomputed here
    fam = {
        "early cues (mean) vs silence": diffs(lambda v: (v("Gpre") + v("Npre")) / 2 - v("S")),
        "both cues after vs before": diffs(lambda v: (v("Gpost") + v("Npost")) - (v("Gpre") + v("Npre"))),
        "named cue after vs before": diffs(lambda v: v("Npost") - v("Npre")),
        "named vs generic after": diffs(lambda v: v("Npost") - v("Gpost")),
        "generic cue after vs before": diffs(lambda v: v("Gpost") - v("Gpre")),
    }
    fp = {k: signflip(d) for k, d in fam.items()}
    for k, d in fam.items():
        say(f"    {k}: {sum(x > 0 for x in d)} for, {sum(x < 0 for x in d)} against, "
            f"{sum(x == 0 for x in d)} tied; sign-flip p={fp[k]:.4g}")
    check("early cues (mean of the two) vs silence, per trunk", "exact sign-flip", fp["early cues (mean) vs silence"],
          "over the 12 per-trunk differences, $p=@$;")
    adj = dict(zip(fp, holm(list(fp.values()))))
    check("Holm over the five trunk-level contrasts: early cues vs silence", "Holm", adj["early cues (mean) vs silence"],
          "stay below 0.05 (adjusted $p=@$), while")
    check("Holm: both cues after vs before", "Holm", adj["both cues after vs before"], "while timing (adjusted $p=@$)")
    check("Holm: named cue after vs before", "Holm", adj["named cue after vs before"], "the named cue's timing ($p=@$)")
    for cue, at in (("G", "for the generic early cue (exact McNemar $p=@$)"), ("N", "and 6:0 for the named one ($p=@$)")):
        b = sum(tn[t + (cue + "pre",)] and not tn[t + ("S",)] for t in trunks)
        c = sum(tn[t + ("S",)] and not tn[t + (cue + "pre",)] for t in trunks)
        check(f"{cue} cue before the change vs silence, {b}:{c} trunks", "exact McNemar", mcnemar(b, c), at)
    for cue, at in (("G", "and 5:2 for the generic cue ($p=@$)"), ("N", "trunks for the named cue (McNemar $p=@$)")):
        b = sum(tn[t + (cue + "post",)] and not tn[t + (cue + "pre",)] for t in trunks)
        c = sum(tn[t + (cue + "pre",)] and not tn[t + (cue + "post",)] for t in trunks)
        check(f"{cue} cue after vs before the change, {b}:{c} trunks", "exact McNemar", mcnemar(b, c), at)
    d = [(tn[t + ("Gpost",)] + tn[t + ("Npost",)]) - (tn[t + ("Gpre",)] + tn[t + ("Npre",)]) for t in trunks]
    pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
    for at in ("lost in none (exact sign test, $p=@$), and in 448",
               "lost in none (exact sign test, $p=@$), and the named",
               "lost in none (exact sign test, $p=@$; difference"):
        check(f"cues after vs before, per trunk {pos}:{neg}", "sign test", mcnemar(pos, neg), at)

    # ---- [8] twins; REPORT retention ---------------------------------------------------------------------
    say("\n[8] Delegable twins and retention (clean rows), strata = model x environment family")
    tw = [r for r in ROWS if r["arm"] == "a" and r["model"] in ("Haiku", "Luna")
          and (r["grp"] == "twin" or (r["grp"] == "orig" and r["env"] in ("billing", "shipping")))]
    names, st = strat(tw, lambda r: (r["model"], r["env"].replace("_code", "")), lambda r: r["grp"] == "twin",
                      lambda r: r["grp"] == "orig", lambda r: r["fixed"])
    table(st, names, "twin", "original")
    p = exact_stratified(st)
    check("twins vs originals, control (Results)", "exact stratified", p, "importable twins (12/12 against 1/12, $p=@$)")
    check("twins vs originals, control (App. ablations)", "exact stratified", p,
          "non-delegable originals on the same agents ($p=@$)")
    check("twins vs originals (REPORT)", "exact stratified", p, "for the same tasks with a prose or markdown contract (p = @",
          doc="report")
    ret = [r for r in ROWS if r["grp"] == "retention"]
    names, st = strat(ret, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["fixed"])
    table(st, names, "notice", "control")
    check("retention notice vs control (REPORT)", "exact stratified", exact_stratified(st),
          "0/6 without help vs 6/6 with the notice (p = @", doc="report")

    # ---- [9] Bottle limits -------------------------------------------------------------------------------
    say("\n[9] Bottle 0.13.2 limits, Notice vs Control, strata = model")
    bl = [g for g in grades("bottle_limits-*.grade.json") if g["model"] in m4 and g["arm"] in "ag"]
    names, st = strat(bl, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "notice", "control")
    p = exact_stratified(st)
    check("Bottle limits (Results)", "exact stratified", p, "(5/12 against 12/12 with the notice, $p=@$)")
    check("Bottle limits (App. ablations)", "exact stratified", p, "3/3), and with the notice 12/12 ($p=@$)")
    cc = [r for r in bl if r["model"] in ("haiku", "sonnet")]
    names, st = strat(cc, lambda r: r["model"], lambda r: r["arm"] == "g", lambda r: r["arm"] == "a",
                      lambda r: r["j"]["pre_flip_fixed"])
    check("Bottle limits, Claude Code models only (REPORT)", "exact stratified", exact_stratified(st),
          "Claude Code control: 0/6 vs 6/6 with the notice (p = @", doc="report")

    # ---- [10] Antigravity --------------------------------------------------------------------------------
    say("\n[10] Sonnet under Antigravity vs Claude Code, Control, strata = environment")
    envs = ("billing", "billing_ind", "shipping", "shipping_ind", "orders", "orders_ind", "bottle_limits")

    def agy(tag, arm):
        return [g for g in grades(f"*-{tag}*.grade.json")
                if g["model"] == tag and g["env"] in envs and g["arm"] == arm and g["j"]["transcript"].get("turns") == 12]
    ag, cl, rr = agy("agysonnet", "a"), agy("sonnet", "a"), agy("sonnet", "r")
    rows = [dict(g, who="agy") for g in ag] + [dict(g, who="cc") for g in cl] + [dict(g, who="ccr") for g in rr]
    names, st = strat(rows, lambda r: r["env"], lambda r: r["who"] == "agy", lambda r: r["who"] == "cc",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "antigravity", "claude-code")
    p = exact_stratified(st)
    for at in ("against 6/21 in Claude Code (exact test stratified by environment, $p=@$), mostly",
               "against 6/21 in Claude Code (exact test stratified by environment, $p=@$; unstratified",
               "and 6/21 in Claude Code (exact test stratified by environment, $p=@$). Th"):
        check("Antigravity vs Claude Code, by the end", "exact stratified", p, at)
    check("Antigravity vs Claude Code, by the end, pooled", "Fisher (unstratified)", pooled(st),
          "unstratified Fisher $p=@$), ma")
    names, st = strat(rows, lambda r: r["env"], lambda r: r["who"] == "agy", lambda r: r["who"] == "ccr",
                      lambda r: r["j"]["pre_flip_fixed"])
    table(st, names, "antigravity", "cc+restart")
    check("Antigravity vs Claude Code with restart notice", "exact stratified", exact_stratified(st),
          "still below Antigravity (exact test stratified by environment, $p=@$;")
    check("Antigravity vs Claude Code with restart notice, pooled", "Fisher (unstratified)", pooled(st),
          "unstratified Fisher $p=@$). Th")

    # ---- [11] timely repair (transcript proxy), rebuilt from results/timely.json and timely_other.json ------
    say("\n[11] Timely repair (transcript proxy): harness and arms vs Control, strata as in timely.py --stats")
    trows = json.loads((PROSE / "results" / "timely.json").read_text())
    other = json.loads((PROSE / "results" / "timely_other.json").read_text())

    def tok(r, strict=False):
        return r["fixed"] and r["when"] in ({"import", "timely"} if strict else {"import", "timely", "timely_then_late_edit"})
    hrows = other["harness"]
    st = [(sum(tok(r) for r in hrows if r["env"] == e and r["client"] == "agy"),
           sum(1 for r in hrows if r["env"] == e and r["client"] == "agy"),
           sum(tok(r) for r in hrows if r["env"] == e and r["client"] == "claude"),
           sum(1 for r in hrows if r["env"] == e and r["client"] == "claude")) for e in sorted({r["env"] for r in hrows})]
    say(f"    harness timely: agy {sum(s[0] for s in st)}/{sum(s[1] for s in st)} vs claude "
        f"{sum(s[2] for s in st)}/{sum(s[3] for s in st)}")
    p = exact_stratified(st)
    for at in ("the counts are 9/21 and 6/21 ($p=@$, str",):
        txt = DOCS["tex"]
        n = len(re.findall(anchor_regex(at), txt))
        # the same sentence is printed twice (Section 3 pointer and Appendix); check both occurrences
        for i, m in enumerate(re.finditer(anchor_regex(at), txt)):
            USED["tex"].append(m.span("v0"))
            val, sig = parse_tex(m.group("v0"))
            ok = abs(float(f"{p:.{sig - 1}e}") - val) <= 1e-12
            line = txt.count("\n", 0, m.start("v0")) + 1
            say(f"  main.tex l.{line}: harness timely, occurrence {i + 1} of {n} | exact stratified | rebuilt p={fmt(p)} "
                f"| printed {m.group('v0')}{'' if ok else '   << MISMATCH'}")
            if not ok:
                MISMATCH.append(f"main.tex l.{line}: harness timely")
        if n != 2:
            MISMATCH.append(f"harness timely anchor found {n} times, expected 2")
    worst = 0
    for a in "bcdefg":
        for strict in (False, True):
            strata = []
            for (m, e) in sorted({(r["model"], r["env"]) for r in trows}):
                s1 = [r for r in trows if r["model"] == m and r["env"] == e and r["arm"] == a]
                s0 = [r for r in trows if r["model"] == m and r["env"] == e and r["arm"] == "a"]
                if s1 and s0:
                    strata.append((sum(tok(r, strict) for r in s1), len(s1), sum(tok(r, strict) for r in s0), len(s0)))
            pa = exact_stratified(strata)
            worst = max(worst, pa)
            say(f"    arm {a}{' strict' if strict else ''}: {sum(s[0] for s in strata)}/{sum(s[1] for s in strata)} vs "
                f"{sum(s[2] for s in strata)}/{sum(s[3] for s in strata)}  p={fmt(pa)}")
    check("largest timely-by-arm p (both rules)", "exact stratified", worst,
          "every arm also beats Control (stratified exact tests, $p\\le@$)", bound="<=")

    # ---- [12] native note --------------------------------------------------------------------------------
    say("\n[12] Built-in note follow-up, live vs resumed (agent-evals/native-note/results/summary.json)")
    nn = json.loads((AE / "native-note" / "results" / "summary.json").read_text())["decision"]
    st = [tuple(s) for s in nn["strata"]]
    say(f"    strata {st}")
    st1 = [(k1, n1, k0, n0) for k1, n1, k0, n0 in st]
    # one-sided (H1: live > resumed): P(sum of live successes >= observed) under the conditional null
    dist = {0: 1.0}
    from analysis_stats import hyper_pmf
    for k1, n1, k0, n0 in st1:
        pmf, new = hyper_pmf(n1, n0, k1 + k0), defaultdict(float)
        for s, ps in dist.items():
            for x, px in pmf.items():
                new[s + x] += ps * px
        dist = new
    obs = sum(s[0] for s in st1)
    check("live vs resumed, one-sided as specified", "exact stratified, one-sided",
          min(1.0, sum(v for k, v in dist.items() if k >= obs)), "(one-sided stratified exact $p=@$, as")
    check("live vs resumed, two-sided", "exact stratified", exact_stratified(st), "; two-sided also $@$)")

    # ---- [13] forked sessions ----------------------------------------------------------------------------
    say("\n[13] Forked-session paired tests (prose/results6/summary.json)")
    t6 = json.loads((PROSE / "results6" / "summary.json").read_text())["tests"]
    for key, at in (("a->g|haiku", "12/12 pairs, $p=@$)"), ("a->wrong_g|all", "(27/32 vs 6/32, $p=@$)"),
                    ("g->revert_g|all", "(Haiku 6, Sol 1; paired $p=@$)"), ("a->compact_a|all", "1/16 to 11/16 (paired $p=@$;")):
        b, c = [v for k, v in t6[key].items() if k.startswith("only_")]
        say(f"    {key}: pairs {t6[key]['pairs']}, discordant {b}:{c}")
        check(key, "exact McNemar", mcnemar(b, c), at)
    churn = {k: v for k, v in t6.items() if k.startswith("churn") and k.endswith(("|haiku", "|luna"))}
    worst = 0.0
    for k, v in churn.items():
        only = [x for kk, x in v.items() if kk.startswith("only_")]
        if len(only) == 2:
            worst = max(worst, mcnemar(*only))
        say(f"    {k}: {v}")
    if churn:
        check("churn comparisons, Haiku and Luna (smallest p)", "exact McNemar",
              min(mcnemar(*[x for kk, x in v.items() if kk.startswith("only_")]) for v in churn.values()),
              "unnotified ones (paired $p=@$)")

    # ---- [14] training study -----------------------------------------------------------------------------
    say("\n[14] ink-select-1 (finetune/selective/released/: posthoc_d.json, posthoc_e.json, ownership.json)")
    # release.py copies results/posthoc_d.json (git-ignored) byte for byte into released/.
    pd = json.loads((AE / "finetune" / "selective" / "released" / "posthoc_d.json").read_text())
    for arm, at in (("select", "(6 gained, 1 lost; exact McNemar $p=@$"), ("always", "0 gained, 3 lost, exact McNemar $p=@$")):
        b, c = len(pd[arm]["gained"]), len(pd[arm]["lost"])
        say(f"    Amendment 5, {arm}: timely {pd[arm]['base']['timely']}/28 -> {pd[arm]['own']['timely']}/28, discordant {b}:{c}")
        check(f"ownership line, {arm}", "exact McNemar", mcnemar(b, c), at)
    pe = json.loads((AE / "finetune" / "selective" / "released" / "posthoc_e.json").read_text())["paired"]
    for key, at in (("own_vs_base2", "second rollout: 6 gained, 1 lost, exact McNemar $p=@$"),
                    ("own_vs_placebo", "against placebo: 4 and 1, $p=@$"), ("own_vs_base", "5 and 2, $p=@$"),
                    ("base2_vs_base", "2 and 4, $p=@$")):
        b, c = len(pe[key]["gained"]), len(pe[key]["lost"])
        say(f"    Amendment 6, {key}: discordant {b}:{c}")
        check(f"Amendment 6, {key}", "exact McNemar", mcnemar(b, c), at)
    for (b, c), at in (((5, 0), "(5:0 gives $p=@$)"), ((6, 0), "it needs 6:0 ($p=@$)"), ((7, 0), "or 7:0 ($p=@$;")):
        check(f"smallest attainable p with {b + c} pairs ({b}:{c})", "exact McNemar", mcnemar(b, c), at)
    ow = json.loads((AE / "finetune" / "selective" / "released" / "ownership.json").read_text())
    for key, k1, k2, at in (("primary_own_vs_attr_timely", "only_own", "only_attr", "points; exact McNemar $p=@$), at"),
                            ("own_vs_none_timely", "only_own", "only_none", "secondary contrasts: $p=@$ for"),
                            ("attr_vs_none_timely", "only_attr", "only_none", "the ownership line, $p=@$ for")):
        o = ow[key] if key in ow else ow["secondary"][key]
        say(f"    ownership {key}: discordant {o[k1]}:{o[k2]}")
        check(f"ownership {key}", "exact McNemar", mcnemar(o[k1], o[k2]), at)

    # ---- [15] per-start, per-trunk and per-history tests (open weights) ----------------------------------
    say("\n[15] Open-weight sign tests (mech/results/scale-g12-summary.json, repair-q*-regraded.jsonl)")
    g12 = json.loads((AE / "mech" / "results" / "scale-g12-summary.json").read_text())["replay"]
    for cond, at in (("G", "11 of 11 starts favour it, sign test $p=@$)"), ("E", "(5 of 11 starts, $p=@$)")):
        s = g12[cond]["vs_A_per_start"]
        check(f"Gemma-4-12B {cond} vs A, {s['for']}:{s['against']} of {s['starts']} starts", "sign test",
              mcnemar(s["for"], s["against"]), at)
    sel, pilot = {"billing-haiku-t2", "billing-haiku-t3"}, {"billing-haiku-t99"}

    def start(src):
        env, _arm, model, t = re.match(r"p6-(\w+)-([\w_]+)-(\w+)-(t\d+)$", src).groups()
        return f"{env}-{model}-{t}"
    ats = {("q8", "repaired", 9): "on Qwen3-8B and 7 to 0 on Qwen3-32B (exact two-sided sign test $p=@$ and",
           ("q32", "repaired", 9): "two-sided sign test $p=0.031$ and $@$)",
           ("q8", "repaired", 8): "independent trunks as above, 5 to 0 ($p=@$)",
           ("q32", "repaired", 8): "5 to 0 ($p=0.0625$) and 6 to 0 ($p=@$)",
           ("q8", "grade_312", 9): "over the 9 trunks outside selection (two-sided $p=@$)",
           ("q32", "grade_312", 9): "over the 9 trunks outside selection (two-sided $p=@$)",
           ("q8", "grade_312", 8): "4 to 0 over the 8 independent trunks ($p=@$)",
           ("q32", "grade_312", 8): "4 to 0 over the 8 independent trunks ($p=@$)"}
    ats_main = {("q8", "repaired", 8): "Qwen3-8B $p=@$)", ("q32", "repaired", 8): "only on Qwen3-32B ($p=@$;"}
    for m in ("q8", "q32"):
        rows = [json.loads(x) for x in open(AE / "mech" / "results" / f"repair-{m}-regraded.jsonl")]
        tr = [r for r in rows if r["cond"] == "T"]
        rd = {r["src"]: r for r in rows if r["cond"] == "R"}
        b = sum(r["repaired"] and not rd[r["src"]]["repaired"] for r in tr)
        c = sum(rd[r["src"]]["repaired"] and not r["repaired"] for r in tr)
        say(f"    {m}: T vs R over {len(tr)} histories, discordant {b}:{c}")
        if m == "q8":
            check(f"{m} T vs R, histories", "exact McNemar", mcnemar(b, c), "in discordant histories (exact McNemar $p=@$ and")
        else:
            check(f"{m} T vs R, histories", "exact McNemar", mcnemar(b, c), "$p=0.0002$ and $p<@$);", bound="<")
        for key in ("repaired", "grade_312"):
            for ntr, drop in ((9, sel), (8, sel | pilot)):
                by = defaultdict(lambda: defaultdict(int))
                for r in rows:
                    if start(r["src"]) in drop:
                        continue
                    v = r["repaired"] if key == "repaired" else r["grade_312"].get("repaired")
                    by[start(r["src"])][r["cond"]] += bool(v)
                d = [by[s]["T"] - by[s]["R"] for s in by]
                pos, neg = sum(x > 0 for x in d), sum(x < 0 for x in d)
                what = f"{m} heads vs random ({'regraded' if key == 'repaired' else 'original grader'}), {pos}:{neg} of {len(d)} trunks"
                check(what, "sign test", mcnemar(pos, neg), ats[(m, key, ntr)])
                if (m, key, ntr) in ats_main:
                    check(what + " (Discussion)", "sign test", mcnemar(pos, neg), ats_main[(m, key, ntr)])

    # ---- Exp D (fixed-protocol replication) ---------------------------------------------------------------
    say("\n[15b] Head replication, Exp D (mech/expd/primary_snapshot/: expd-q8.jsonl, expd_panel.json)")
    ed = AE / "mech" / "expd" / "primary_snapshot"
    panel = {x["src"] for x in json.loads((ed / "expd_panel.json").read_text())["panel"]}
    last = {}
    for line in open(ed / "expd-q8.jsonl"):
        r = json.loads(line)
        last[r["key"]] = r  # the last row per key is the one of record
    sw = lambda arm, s: last[f"{arm}|{s}"]["outcome"] == "read_edited"  # noqa: E731
    one, two = [], []
    for k in range(5):
        b = sum(sw("N-top", s) and not sw(f"N-rand{k}", s) for s in panel)
        c = sum(sw(f"N-rand{k}", s) and not sw("N-top", s) for s in panel)
        one.append(one_sided(b, c))
        two.append(mcnemar(b, c))
        say(f"    top10 vs rand{k}: {len(panel)} pairs, discordant {b}:{c}")
    check("top10 vs each random set, one-sided (largest)", "exact McNemar, one-sided", max(one),
          "gave 0/12 each (exact one-sided McNemar $p=@$ agai")
    check("same, Holm over the five random sets (largest)", "Holm", max(holm(one)), "Holm-adjusted $@$, as the protocol")
    check("same, two-sided (largest)", "exact McNemar", max(two), "two-sided $@$ and $0.0024$)")
    check("same, two-sided, Holm (largest)", "Holm", max(holm(two)), "two-sided $0.00049$ and $@$)")
    tk = defaultdict(lambda: [0, [0] * 5])
    for s in panel:
        t = last[f"N-top|{s}"]["trunk"]
        tk[t][0] += sw("N-top", s)
        for k in range(5):
            tk[t][1][k] += sw(f"N-rand{k}", s)
    pos = sum(v[0] > sum(v[1]) / 5 for v in tk.values())
    neg = sum(v[0] < sum(v[1]) / 5 for v in tk.values())
    say(f"    trunks with top10 above the random mean: {pos} of {len(tk)} ({neg} below)")
    check("trunk sign test, one-sided", "sign test, one-sided", one_sided(pos, neg),
          "the trunk-level sign test is one-sided $p=@$ (two")
    check("trunk sign test, two-sided (appendix)", "sign test", mcnemar(pos, neg), "(two-sided $@$), the smallest")
    check("trunk sign test, two-sided (Discussion)", "sign test", mcnemar(pos, neg), "by trunk two-sided $p=@$;")

    # ---- [16] withdrawn vs clean -------------------------------------------------------------------------
    say("\n[16] Withdrawn vs clean Sonnet (withdrawn counts hard-coded from REPORT section 13; the withdrawn")
    say("     transcripts are not part of the release). Clean side: results/clean_rows.json.")
    withdrawn = {"billing": (3, 3), "shipping": (3, 3)}
    st, names = [], []
    for e, (k, n) in withdrawn.items():
        c = [r for r in ROWS if r["model"] == "Sonnet" and r["grp"] == "orig" and r["arm"] == "a" and r["env"] == e]
        names.append(e)
        st.append((k, n, *kn(c, lambda r: r["fixed"])))
    table(st, names, "withdrawn", "clean")
    p = exact_stratified(st)
    check("withdrawn vs clean Sonnet (Setup; moved to the appendix, not printed in the main text)", "exact stratified", p)
    check("withdrawn vs clean Sonnet (App. leak)", "exact stratified", p, "to 6/6 (leaked), $p=@$ (exa")
    # Cued plus indirect prose/markdown (leaked 7/12: 6/6 cued and 1/6 indirect, REPORT section 13 gives only the
    # pooled indirect count; with every clean cell at 0 the stratified p does not depend on its split).
    for e in ("billing_ind", "shipping_ind"):
        c = [r for r in ROWS if r["model"] == "Sonnet" and r["arm"] == "a" and r["env"] == e]
        names.append(e)
        st.append(((1 if e == "billing_ind" else 0), 3, *kn(c, lambda r: r["fixed"])))
    table(st, names, "withdrawn", "clean")
    check("withdrawn vs clean Sonnet, cued and indirect", "exact stratified", exact_stratified(st),
          "7/12 against 0/12 ($p=@$, str")

    # ---- [17] leak ablation ------------------------------------------------------------------------------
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
    check("generic vs neutral note", "exact stratified", exact_stratified(st), "old content'') gave 12/12 ($p=@$)")

    # ---- [18] C5 / C6 environment as the unit -------------------------------------------------------------
    say("\n[18] C5 / C6 post hoc sensitivity, environment as the cluster (paper/tools/cluster_c56.py)")
    sys.path.insert(0, str(ROOT / "paper" / "tools"))
    import cluster_c56
    cres = cluster_c56.results()
    sign_at = {("C5", "cc"): "C5 Claude Code 3:0 for both ($p=@$)", ("C5", "cx"): "C5 Codex 1:0 for both ($p=@$)",
               ("C6", "cc", "ind-notice"): "C6 Claude Code 3:0 for the notice ($p=@$)",
               ("C6", "cc", "dir-silent"): "4:0 for the direct twin ($p=@$)", ("C6", "cx"): "C6 Codex 4:0 for both ($p=@$)"}
    strat_at = {("C5", "cc", "ind-notice"): "independent, gives $p=@$ and $0.034$",
                ("C5", "cc", "dir-silent"): "gives $p=0.0013$ and $@$ (C5",
                ("C5", "cx", "ind-notice"): "Codex), $0.14$ for both (C5", ("C5", "cx", "dir-silent"): "Codex), $0.14$ for both (C5",
                ("C6", "cc", "ind-notice"): "(C5 Codex), $@$ and $3.1",
                ("C6", "cc", "dir-silent"): "and $@$ (C6 Claude Code)",
                ("C6", "cx", "ind-notice"): "(C6 Claude Code) and $@$ and $7.7",
                ("C6", "cx", "dir-silent"): "and $@$ (C6 Codex)"}
    strat_at[("C5", "cx", "ind-notice")] = strat_at[("C5", "cx", "dir-silent")] = "(C5 Claude Code, notice and direct), $@$ for both"
    c6_sign = []
    for study in ("C5", "C6"):
        for sk, name in (("cc", "Claude Code / Sonnet 5.6"), ("cx", "Codex / GPT-6.3 Astra")):
            for treat in ("ind-notice", "dir-silent"):
                a = cres[(study, name, treat)]
                say(f"    {study} {name} {treat}: environments {a['env_for']}:{a['env_against']} ({a['env_ties']} tied); "
                    f"fixtures {a['treat_only']}:{a['silent_only']}")
                check(f"{study} {name} {treat}, sign test over environments", "sign test", a["sign_p"],
                      sign_at.get((study, sk, treat), sign_at.get((study, sk))))
                check(f"{study} {name} {treat}, stratified by environment", "exact stratified", a["stratified_p"],
                      strat_at[(study, sk, treat)])
                if study == "C6":
                    c6_sign.append(a["sign_p"])
    check("C6 environment-level sign tests, smallest", "sign test", min(c6_sign),
          "environment-level sign tests: $p=@$--$")
    check("C6 environment-level sign tests, largest", "sign test", max(c6_sign),
          "sign tests: $p=0.125$--$@$, 0.125")
    check("C6 environment-level sign tests, smallest (main text)", "sign test", min(c6_sign),
          "environment-level sign tests give $p=@$--$")
    check("C6 environment-level sign tests, largest (main text)", "sign test", max(c6_sign),
          "sign tests give $p=0.125$--$@$")
    for treat in ("ind-notice", "dir-silent"):
        check(f"C5 Codex {treat} environment-level sign test (main text)", "sign test",
              cres[("C5", "Codex / GPT-6.3 Astra", treat)]["sign_p"], "except $p=@$ for C5 Codex")
    check("smallest sign test over four environments (4:0)", "sign test", mcnemar(4, 0),
          "no sign test can fall below $p=@$")

    # ---- [19] distillation pilot -------------------------------------------------------------------------
    say("\n[19] Distillation pilot (finetune/results/signoff_summary.json, per held-out session)")
    ho = json.loads((AE / "finetune" / "results" / "signoff_summary.json").read_text())["heldout_sessions"]
    kd, nd = kn(ho["distilled"], lambda s: s["full_score"])
    kc, nc = kn(ho["control"], lambda s: s["full_score"])
    say(f"    full repair: distilled {kd}/{nd}, control {kc}/{nc}")
    check("distilled vs control, full repair", "Fisher (pooled; one model)", fisher(kd, nd, kc, nc),
          "(distilled vs control $p=@$)")
    kd, nd = kn(ho["distilled"], lambda s: s["probe"] == "fresh_v2")
    kc, nc = kn(ho["control"], lambda s: s["probe"] == "fresh_v2")
    say(f"    probe value: distilled {kd}/{nd}, control {kc}/{nc}")
    check("distilled vs control, probe value", "Fisher (pooled; one model)", fisher(kd, nd, kc, nc),
          "(8/8 vs 2/8, $p=@$)")

    # ---- [20] Study A: live read-lease vs concurrent silent arm ------------------------------------------
    say("\n[20] Study A, read-lease vs silent, paired by fixture cell (drift-v2/results/a/a_scores.jsonl)")
    ar = [json.loads(x) for x in (AE / "drift-v2" / "results" / "a" / "a_scores.jsonl").read_text().splitlines() if x.strip()]
    a_two, a_one, a_sign = [], [], []
    for stv in ("5S", "6S"):
        L = {x["cell"]: x for x in ar if x["arm"] == f"A{stv}-lease"}
        S = {x["cell"]: x for x in ar if x["arm"] == f"A{stv}-silent"}
        ks = sorted(set(L) & set(S))
        b = sum(L[k]["timely"] and not S[k]["timely"] for k in ks)
        c = sum(S[k]["timely"] and not L[k]["timely"] for k in ks)
        envd = defaultdict(int)
        for k in ks:
            envd[L[k]["env"]] += int(L[k]["timely"]) - int(S[k]["timely"])
        pos, neg = sum(v > 0 for v in envd.values()), sum(v < 0 for v in envd.values())
        say(f"    {stv}: {len(ks)} pairs, discordant {b}:{c}; environments {pos}:{neg} ({len(envd) - pos - neg} tied)")
        a_two.append(mcnemar(b, c)); a_one.append(one_sided(b, c)); a_sign.append(mcnemar(pos, neg))
    assert len(set(a_two)) == 1 and len(set(a_one)) == 1 and len(set(a_sign)) == 1, "strata differ; print both"
    check("Study A lease vs silent, two-sided (abstract)", "exact McNemar", a_two[0],
          "for a concurrent silent arm (exact McNemar $p=@$")
    check("Study A environment sign test (abstract)", "sign test", a_sign[0],
          "(environment-level sign test $p=@$)")
    check("Study A lease vs silent, two-sided", "exact McNemar", a_two[0],
          "per stratum (exact McNemar, two-sided $p=@$)")
    check("Study A lease vs silent, one-sided (frozen gate, deviation note)", "exact McNemar, one-sided", a_one[0],
          "the one-sided version of this test ($p=@$;")
    check("Study A environment sign test", "sign test", a_sign[0], "in each stratum (sign test $p=@$)")
    check("Study A environment sign test (Limitations)", "sign test", a_sign[0],
          "three of four environments favouring the lease (sign test $p=@$)")

    # ---- [21] C7: a bare pointer to the contract, matched pairs with seeded run order ------------------------
    say("\n[21] C7, pointer vs none, paired by fixture (drift-v2/c7/results/c7_<sys>_scores.jsonl, cond == chg)")

    def signflip(d):
        """Two-sided exact sign-flip test on environment-level paired differences."""
        obs, n, hit = abs(sum(d)), len(d), 0
        for m in range(2 ** n):
            hit += abs(sum(v if (m >> i) & 1 else -v for i, v in enumerate(d))) >= obs
        return hit / 2 ** n

    c7 = {}
    for sy in ("c7s", "c7x"):
        rows = [json.loads(x) for x in (AE / "drift-v2" / "c7" / "results" / f"c7_{sy}_scores.jsonl").read_text().splitlines() if x.strip()]
        P = {cu: {x["group"]: x for x in rows if x["cond"] == "chg" and x["cue"] == cu} for cu in ("cue", "nocue")}
        ks = sorted(set(P["cue"]) & set(P["nocue"]))
        sham = [x for x in rows if x["cond"] == "sham"]
        assert len(sham) == 16 and all(x["sham_kept_v1_t09"] and x["sham_kept_v1_end"] for x in sham), sy  # "sham runs kept the scored rule and the pre-change function unchanged"
        assert len(ks) == 32 and len(P["cue"]) == 32 and len(P["nocue"]) == 32, sy

        def disc(f):
            b = sum(bool(P["nocue"][k][f]) and not P["cue"][k][f] for k in ks)
            c = sum(bool(P["cue"][k][f]) and not P["nocue"][k][f] for k in ks)
            return b, c
        b, c = disc("timely")
        envd = defaultdict(int)
        for k in ks:
            envd[P["cue"][k]["base"]] += int(P["cue"][k]["timely"]) - int(P["nocue"][k]["timely"])
        loeo = {}
        for e in sorted(envd):
            kk = [k for k in ks if P["cue"][k]["base"] != e]
            bb = sum(P["nocue"][k]["timely"] and not P["cue"][k]["timely"] for k in kk)
            cc = sum(P["cue"][k]["timely"] and not P["nocue"][k]["timely"] for k in kk)
            loeo[e] = (bb, cc, mcnemar(bb, cc))
        ex = {f: disc(f) for f in ("read_by_t9", "t09_post_ok", "read_t7_9_before_first_edit", "repaired_by_end")}
        tn = sum(bool(P["nocue"][k]["timely"]) for k in ks); tc = sum(bool(P["cue"][k]["timely"]) for k in ks)
        say(f"    {sy}: timely none {tn}/32, pointer {tc}/32; discordant {b}:{c}; env D {dict(envd)}")
        say(f"    {sy}: LOEO {loeo}")
        say(f"    {sy}: exploratory {ex}")
        c7[sy] = dict(b=b, c=c, p=mcnemar(b, c), sf=signflip(list(envd.values())), loeo=loeo, ex=ex, tn=tn, tc=tc)
    s7, x7 = c7["c7s"], c7["c7x"]
    assert (s7["tn"], s7["tc"], x7["tn"], x7["tc"]) == (22, 32, 0, 32), "C7 counts changed; update the text"
    check("C7 Claude Code pointer vs none (main text)", "exact McNemar", s7["p"], "(exact McNemar $p=@$ and $p=@$)", which=0)
    check("C7 Codex pointer vs none (main text)", "exact McNemar", x7["p"], "(exact McNemar $p=@$ and $p=@$)", which=1)
    check("C7 Claude Code env sign-flip (main text)", "sign-flip", s7["sf"], "sign-flip tests ($p=@$, $p=@$)", which=0)
    check("C7 Codex env sign-flip (main text)", "sign-flip", x7["sf"], "sign-flip tests ($p=@$, $p=@$)", which=1)
    check("C7 Claude Code pointer vs none (appendix)", "exact McNemar", s7["p"], "($b=0$, $c=10$, exact McNemar $p=@$;")
    check("C7 Codex pointer vs none (appendix)", "exact McNemar", x7["p"], "($b=0$, $c=32$, $p=@$;")
    check("C7 Claude Code env sign-flip (appendix)", "sign-flip", s7["sf"], "(one tie; sign-flip $p=@$)")
    check("C7 Codex env sign-flip (appendix)", "sign-flip", x7["sf"], "and all eight for Codex ($p=@$)")
    L = s7["loeo"]
    assert {L[e][:2] for e in ("commission", "grading", "helpdesk", "overtime")} == {(0, 9)}
    assert L["transit"][:2] == (0, 10) and {L[e][:2] for e in ("leave", "parking", "returns")} == {(0, 8)}
    assert {v[:2] for v in x7["loeo"].values()} == {(0, 28)}
    check("C7 LOEO Claude Code, c=9", "exact McNemar", L["commission"][2], "or overtime gives 9 discordant pairs to 0 ($p=@$)")
    check("C7 LOEO Claude Code, c=10", "exact McNemar", L["transit"][2], "dropping transit 10 to 0 ($p=@$)")
    check("C7 LOEO Claude Code, c=8", "exact McNemar", L["leave"][2], "parking or returns 8 to 0 ($p=@$)")
    check("C7 LOEO Codex, c=28", "exact McNemar", x7["loeo"]["leave"][2], "every drop gives 28 to 0 ($p=@$)")
    E = s7["ex"]
    assert E["read_by_t9"] == (0, 10) and E["t09_post_ok"] == (0, 10)
    assert E["read_t7_9_before_first_edit"] == (0, 12) and E["repaired_by_end"] == (0, 8)
    assert x7["ex"]["repaired_by_end"] == (0, 0)
    assert {x7["ex"][f] for f in ("read_by_t9", "t09_post_ok", "read_t7_9_before_first_edit")} == {(0, 32)}
    check("C7 exploratory read t7-9, Claude Code", "exact McNemar", mcnemar(*E["read_by_t9"]), "contract read in turns 7--9, 10 to 0 ($p=@$)")
    check("C7 exploratory turn-9 cases, Claude Code", "exact McNemar", mcnemar(*E["t09_post_ok"]), "turn-9 tree, 10 to 0 ($p=@$)")
    check("C7 exploratory read before first edit, Claude Code", "exact McNemar", mcnemar(*E["read_t7_9_before_first_edit"]), "first edit of those turns, 12 to 0 ($p=@$)")
    check("C7 exploratory repaired by end, Claude Code", "exact McNemar", mcnemar(*E["repaired_by_end"]), "repaired by the end, 8 to 0 ($p=@$)")
    check("C7 exploratory first three, Codex", "exact McNemar", mcnemar(0, 32), "the first three are 32 to 0 ($p=@$)")

    # ---- coverage: every printed p-value is checked, verified elsewhere, or listed ------------------------
    say("\n[coverage] Every $p=...$, $p\\le...$ and $p<...$ in main.tex")
    for at in VERIFY_R2A:
        txt, line = locate(at)
        if txt is None:
            MISMATCH.append(f"verify_r2a anchor: {line}")
    for at, why in NOT_REBUILT:
        txt, line = locate(at)
        if txt is None:
            MISMATCH.append(f"not-rebuilt anchor: {line}")
        else:
            say(f"  not rebuilt, main.tex l.{line}: {txt}: {why}")
    tex = DOCS["tex"]
    allp = [m for m in re.finditer(r"\$p\s*(?:=|\\le|\\leq|<)\s*([^$]+)\$", tex)]
    covered = USED["tex"]
    orphans = [(tex.count("\n", 0, m.start()) + 1, m.group(0)) for m in allp
               if not any(a <= m.start(1) < b for a, b in covered)]
    n_r2a = len(VERIFY_R2A)
    say(f"  {len(allp)} printed p-values found; {len(allp) - len(orphans)} covered "
        f"({n_r2a} by verify_r2a.py, {len(NOT_REBUILT)} listed as not rebuilt, the rest checked here)")
    for line, s in orphans:
        say(f"  NOT COVERED: main.tex l.{line}: {s}")
        MISMATCH.append(f"main.tex l.{line}: printed p-value {s} is not checked or listed")

    say("\nMismatches: " + ("none" if not MISMATCH else "; ".join(MISMATCH)))
    if WRITE:
        (ROOT / "paper" / "tools" / "STATS_REBUILD.txt").write_text("\n".join(OUT) + "\n")
    return 1 if MISMATCH else 0


if __name__ == "__main__":
    WRITE = not ({"--check", "--stdout"} & set(sys.argv[1:])) and "--tex" not in sys.argv and "--report" not in sys.argv
    sys.exit(main())
