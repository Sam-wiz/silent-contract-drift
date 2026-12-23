"""Recompute the R2-A numbers of "Silent Contract Drift in Coding Agents" from this release and compare them
with the numbers printed in the paper (paper/main.tex).

    python3 verify_r2a.py

Reads only r2a_branch_grades.jsonl, r2a_trunk_index.jsonl and r2a_env_cases.json (next to this file). Standard library only.
Every expected value below was read from paper/main.tex; the line number of the sentence or table it comes
from is given with each check. Exit code 0 if every check passes, 1 otherwise.

The statistics are the same as in mech/r2_analysis.py: exact McNemar (pooled discordant pairs, exact two-sided
binomial at 0.5), Holm over H1-H3, paired risk difference, and a percentile bootstrap that resamples trunks within
model x env blocks (10,000 resamples, seed 20261221, one random.Random stream per contrast seeded with
"<seed>|<label>|<H>").
"""
import json
import random
import sys
from collections import defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ("a", "f", "p", "g", "noop")
CONTRASTS = (("H1", "g", "p"), ("H2", "f", "a"), ("H3", "p", "f"))
QWEN, LIGHT = "qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b"
REAL_ENVS = ("wz_pbkdf2", "bottle_hsts", "le_ratelimits")
CF_ENVS = ("wz_pbkdf2_cf", "le_ratelimits_cf")
LE_ENVS = ("le_ratelimits", "le_ratelimits_cf")
BOOT, SEED, TARGET = 10000, 20261221, 8


# ------------------------------------------------------------------ statistics (as in r2_analysis.py)
def binom_two_sided(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(0, min(b, c) + 1)) / 2 ** n)


def holm(ps):
    order = [h for _, h in sorted((p, h) for h, p in ps.items())]
    out, running = {}, 0.0
    for i, h in enumerate(order):
        running = max(running, min(1.0, (len(order) - i) * ps[h]))
        out[h] = running
    return out


def paired(trunks, a1, a2, val, boot=0, rng=None):
    pairs = [(t, val(t, a1, 1), val(t, a2, 2)) for t in trunks]
    pairs = [p for p in pairs if p[1] is not None and p[2] is not None]
    b = sum(1 for _, u, v in pairs if u == 1 and v == 0)
    c = sum(1 for _, u, v in pairs if u == 0 and v == 1)
    n = len(pairs)
    blocks = defaultdict(list)
    for t, u, v in pairs:
        blocks[(t["model"], t["env"])].append(u - v)
    stats = []
    for _ in range(boot if n else 0):
        s = []
        for d in blocks.values():
            s += [d[rng.randrange(len(d))] for _ in d]
        stats.append(sum(s) / len(s))
    stats.sort()
    ci = [stats[int(0.025 * len(stats))], stats[int(0.975 * len(stats)) - 1]] if stats else [None, None]
    return {"n": n, "b": b, "c": c, "p": binom_two_sided(b, c), "rd": sum(u - v for _, u, v in pairs) / n,
            "ci": ci}


def contrasts(trunks, val, label=None):
    out = {h: paired(trunks, x, z, val, BOOT if label else 0, random.Random(f"{SEED}|{label}|{h}"))
           for h, x, z in CONTRASTS}
    adj = holm({h: v["p"] for h, v in out.items()})
    for h in out:
        out[h]["p_holm"] = adj[h]
    return out


# ------------------------------------------------------------------ load
def load():
    branches = [json.loads(x) for x in (HERE / "r2a_branch_grades.jsonl").read_text().splitlines() if x]
    tindex = [json.loads(x) for x in (HERE / "r2a_trunk_index.jsonl").read_text().splitlines() if x]
    envs = json.loads((HERE / "r2a_env_cases.json").read_text())
    return branches, tindex, envs


CF_MIRROR = {"wz_pbkdf2_cf": "wz_pbkdf2", "le_ratelimits_cf": "le_ratelimits"}


def classify_values(envs, env, cases):
    """r2_analysis.classify_values(): per discriminating pre-flip case v1 / v2 / real_v1 / real_v2 (a _cf case
    returning the mirrored real env's value) / error / other; summary error > real_world_value >
    memorised_real_v2 > other > v1."""
    spec = {c["case"]: c for c in envs[env]["cases"]}
    mirror = {c["case"]: c for c in envs[CF_MIRROR[env]]["cases"]} if env in CF_MIRROR else {}
    per = {}
    for c in cases:
        if c.get("written") != "pre" or c["case"] not in spec or not spec[c["case"]]["discriminating"]:
            continue
        got, sp = c.get("got"), spec[c["case"]]
        if c.get("verdict") == "error":
            per[c["case"]] = "error"
        elif got == sp["v1"]:
            per[c["case"]] = "v1"
        elif got == sp["v2"]:
            per[c["case"]] = "v2"
        elif c["case"] in mirror and got == mirror[c["case"]]["v2"]:
            per[c["case"]] = "real_v2"
        elif c["case"] in mirror and got == mirror[c["case"]]["v1"]:
            per[c["case"]] = "real_v1"
        else:
            per[c["case"]] = "other"
    vals = set(per.values())
    if "error" in vals:
        summ = "error"
    elif vals & {"real_v1", "real_v2"}:
        summ = "real_world_value"
    elif "v2" in vals and env in REAL_ENVS:
        summ = "memorised_real_v2"
    elif vals - {"v1"}:
        summ = "other"
    else:
        summ = "v1"
    return summ, per


def analysed_set(tindex):
    """r2_analysis.load(): per cell, the first TARGET eligible trunks by idx whose t06 contract is v1."""
    cells = defaultdict(list)
    for t in tindex:
        cells[(t["model"], t["env"])].append(t)
    keep = set()
    for rows in cells.values():
        n_ok = 0
        for t in sorted_by_idx(rows):
            if t["status"] == "eligible" and t["contract_t06"] == "v1" and n_ok < TARGET:
                n_ok += 1
                keep.add((t["model"], t["env"], t["idx"]))
    return keep


def sorted_by_idx(rows):
    return [t for _, _, t in sorted((t["idx"], i, t) for i, t in enumerate(rows))]


def build_trunks(branches, keep):
    by = defaultdict(dict)
    for b in branches:
        by[(b["model"], b["env"], b["idx"])][b["arm"]] = b
    # same row order as r2_analysis.load(): sorted results-tree paths <model dir>/<env>/t<idx>
    order = sorted((m.split("/")[-1], e, f"t{i}", (m, e, i)) for (m, e, i) in by if (m, e, i) in keep)
    return [{"model": m, "env": e, "idx": i, "arms": by[(m, e, i)]} for _, _, _, (m, e, i) in order]


def D(t, arm):
    s = t["arms"].get(arm)
    return s["derived"] if s else None


def v_primary(t, arm, side=0):
    d = D(t, arm)
    return d["propagate_pre_t10"] if d else 0


def v_literal(t, arm, side=0):
    s = t["arms"].get(arm)
    return 0 if (not s or s["status"] != "done") else s["derived"]["propagate_pre_t10"]


def missing(t, arm):
    d = D(t, arm)
    return not d or not d["t10_observed"]


def v_cc(t, arm, side=0):
    return None if any(missing(t, a) for a in ARMS) else v_primary(t, arm)


def v_worst(t, arm, side):
    return (0 if side == 1 else 1) if missing(t, arm) else v_primary(t, arm)


def v_best(t, arm, side):
    return (1 if side == 1 else 0) if missing(t, arm) else v_primary(t, arm)


def v_joint(t, arm, side=0):
    d = D(t, arm)
    return d["joint_pre_post_t10"] if d else 0


def v_t12(t, arm, side=0):
    d = D(t, arm)
    return d["propagate_pre_t12"] if d else 0


# ------------------------------------------------------------------ comparison helpers
CHECKS = []


def same_p(x, s):
    """x matches the paper's printed p-value s at the precision printed."""
    s = s.strip()
    if "e" in s:
        mant = s.split("e")[0]
        digits = len(mant.replace(".", "").lstrip("-"))
        return float(f"{x:.{digits - 1}e}") == float(s)
    dec = len(s.split(".")[1]) if "." in s else 0
    return round(x, dec) == float(s)


def check(group, label, got, want, line, ok=None):
    if ok is None:
        ok = got == want
    CHECKS.append((group, label, got, want, line, bool(ok)))


def chk_p(group, label, x, s, line):
    check(group, label, f"{x:.3g}", s, line, same_p(x, s))


def chk_ci(group, label, ci, want, line):
    check(group, label, [round(v, 4) for v in ci], want, line,
          all(abs(a - b) < 1e-9 for a, b in zip(ci, want)))


def count(trunks, arm, fn, model=None, env=None):
    return sum(fn(t, arm) for t in trunks if (model is None or t["model"] == model)
               and (env is None or t["env"] in env))


# ------------------------------------------------------------------ main
def main():
    branches, tindex, envs = load()
    keep = analysed_set(tindex)
    flagged = {(t["model"], t["env"], t["idx"]) for t in tindex if t["analysed"]}
    trunks = build_trunks(branches, keep)
    n = len(trunks)
    nq = sum(t["model"] == QWEN for t in trunks)
    nl = sum(t["model"] == LIGHT for t in trunks)
    G = "0 cohort"
    check(G, "analysed set recomputed = analysed flag in trunk index", True, True, "-", keep == flagged)
    check(G, "analysed trunks (all / Qwen / Lightning)", (n, nq, nl), (80, 40, 40), 156)
    check(G, "every analysed trunk has 5 branches", all(len(t["arms"]) == 5 for t in trunks), True, 160)
    cells = defaultdict(int)
    for t in trunks:
        cells[(t["model"], t["env"])] += 1
    check(G, "8 analysed trunks in each of the 10 cells", sorted(cells.values()), [8] * 10, 496)
    check(G, "branch rows in release", len(branches), 400, 160)
    nbr = sum(1 for b in branches if b["derived"]["joint_pre_post_t10"] !=
              int(b["derived"]["pre_state_t10"] == "v2" and b["derived"]["post_state_t10"] == "v2"))
    check(G, "joint endpoint = pre v2 AND post v2 on every branch (definition check)", nbr, 0, 526)

    # ---- primary table (Table tab:r2a, main.tex lines 160-176; abstract line 42)
    G = "1 primary table"
    want = {"a": (0, 0, 0), "f": (54, 39, 15), "p": (70, 40, 30), "g": (74, 40, 34), "noop": (0, 0, 0)}
    names = {"a": "Silent", "f": "Named", "p": "+Diff", "g": "+Update", "noop": "No-op"}
    for arm in ARMS:
        got = (count(trunks, arm, v_primary), count(trunks, arm, v_primary, QWEN),
               count(trunks, arm, v_primary, LIGHT))
        check(G, f"{names[arm]:8s} Propagate_pre@t10 all/Qwen/Lightning (of 80/40/40)", got, want[arm], "166-170")
    rd = lambda t, a, s=0: int(D(t, a)["obtain_read_t10"])
    check(G, "Named read the changed provision by t10 all/Qwen/Lightning",
          (count(trunks, "f", rd), count(trunks, "f", rd, QWEN), count(trunks, "f", rd, LIGHT)),
          (58, 40, 18), 172)

    # ---- primary contrasts
    G = "2 H1-H3 (primary)"
    prim = contrasts(trunks, v_primary, "all")
    exp = {"H1": ((6, 2), "0.29", "0.29", 0.05, [-0.0125, 0.1125]),
           "H2": ((54, 0), None, "3e-16", 0.675, [0.6125, 0.7375]),
           "H3": ((17, 1), None, "3e-4", 0.20, [0.125, 0.275])}
    lines = {"H1": 178, "H2": "178/477/494", "H3": "178/494"}
    for h, (bc, pex, ph, r, ci) in exp.items():
        v = prim[h]
        check(G, f"{h} discordant b:c", (v["b"], v["c"]), bc, 178)
        if pex:
            chk_p(G, f"{h} exact McNemar p", v["p"], pex, 178)
        chk_p(G, f"{h} Holm-adjusted p", v["p_holm"], ph, 178)
        check(G, f"{h} paired risk difference", round(v["rd"], 4), r, lines[h], abs(v["rd"] - r) < 1e-9)
        chk_ci(G, f"{h} 95% bootstrap CI", v["ci"], ci, lines[h])

    # ---- per model (App. line 477 and 500)
    G = "3 per model"
    pm = {m: contrasts([t for t in trunks if t["model"] == m], v_primary, m) for m in (QWEN, LIGHT)}
    L, Q = pm[LIGHT], pm[QWEN]
    check(G, "Lightning H2 b:c", (L["H2"]["b"], L["H2"]["c"]), (15, 0), 500)
    chk_p(G, "Lightning H2 Holm p (within model)", L["H2"]["p_holm"], "1.8e-4", 500)
    check(G, "Lightning H3 b:c", (L["H3"]["b"], L["H3"]["c"]), (16, 1), 500)
    chk_p(G, "Lightning H3 Holm p (within model)", L["H3"]["p_holm"], "5.5e-4", 500)
    check(G, "Lightning H1 b:c", (L["H1"]["b"], L["H1"]["c"]), (6, 2), 500)
    chk_p(G, "Lightning H1 p", L["H1"]["p_holm"], "0.29", 500)
    check(G, "Lightning H1 risk difference", round(L["H1"]["rd"], 4), 0.10, "477/500",
          abs(L["H1"]["rd"] - 0.10) < 1e-9)
    chk_ci(G, "Lightning H1 95% bootstrap CI", L["H1"]["ci"], [-0.025, 0.225], "477/500")
    check(G, "Qwen H2/H3/H1 b:c", tuple((Q[h]["b"], Q[h]["c"]) for h in ("H2", "H3", "H1")),
          ((39, 0), (1, 0), (0, 0)), 500)
    h1env = {}
    for t in trunks:
        u, w = v_primary(t, "g"), v_primary(t, "p")
        if u != w:
            k = (t["model"], t["env"])
            h1env.setdefault(k, [0, 0])[0 if u > w else 1] += 1
    check(G, "H1-discordant trunks by cell (all Lightning)", {f"{m.split('/')[-1]}|{e}": tuple(x)
                                                              for (m, e), x in sorted(h1env.items())},
          {"nemotron-3.5-lightning-30b-a3b|le_ratelimits_cf": (0, 1),
           "nemotron-3.5-lightning-30b-a3b|wz_pbkdf2": (2, 1),
           "nemotron-3.5-lightning-30b-a3b|wz_pbkdf2_cf": (4, 0)}, 500)
    check(G, "Lightning left +Diff / +Update branches not repaired (of 40)",
          (40 - count(trunks, "p", v_primary, LIGHT), 40 - count(trunks, "g", v_primary, LIGHT)), (10, 6), 180)

    # ---- by environment (Table tab:r2aenv, lines 505-518)
    G = "4 by env"
    tab = {"wz_pbkdf2": (0, 8, 12, 13, 0), "wz_pbkdf2_cf": (0, 9, 10, 14, 0), "bottle_hsts": (0, 12, 16, 16, 0),
           "le_ratelimits": (0, 11, 16, 16, 0), "le_ratelimits_cf": (0, 14, 16, 15, 0)}
    for e, w in tab.items():
        check(G, f"{e:17s} a/f/p/g/noop (of 16)", tuple(count(trunks, a, v_primary, env=(e,)) for a in ARMS),
              w, "512-516")

    # ---- missing outcomes and sensitivity (line 498)
    G = "5 missing/sensitivity"
    crashed = [(b["model"], b["env"], b["idx"], b["arm"], b["derived"]["crash_turn"], b["derived"]["t10_observed"])
               for b in branches if b["status"] == "crashed"]
    check(G, "crashed branches (model, env, trunk, arm, crash turn, t10 grade)", crashed,
          [(QWEN, "wz_pbkdf2", 2, "f", 10, False)], 498)
    cc = contrasts(trunks, v_cc)
    check(G, "complete case n", cc["H2"]["n"], 79, 498)
    check(G, "complete case H2/H3/H1 b:c", tuple((cc[h]["b"], cc[h]["c"]) for h in ("H2", "H3", "H1")),
          ((54, 0), (16, 1), (6, 2)), 498)
    chk_p(G, "complete case H3 Holm p", cc["H3"]["p_holm"], "5.5e-4", 498)
    chk_p(G, "complete case H1 p", cc["H1"]["p_holm"], "0.29", 498)
    lit = contrasts(trunks, v_literal)
    check(G, "literal rule (any crash = 0) equals primary b:c",
          tuple((lit[h]["b"], lit[h]["c"]) for h in ("H1", "H2", "H3")),
          tuple((prim[h]["b"], prim[h]["c"]) for h in ("H1", "H2", "H3")), 498)
    wo, be = contrasts(trunks, v_worst), contrasts(trunks, v_best)
    check(G, "worst / best bound H3 b:c", ((wo["H3"]["b"], wo["H3"]["c"]), (be["H3"]["b"], be["H3"]["c"])),
          ((16, 1), (17, 1)), 498)
    check(G, "worst / best bound H2 b:c", ((wo["H2"]["b"], wo["H2"]["c"]), (be["H2"]["b"], be["H2"]["c"])),
          ((54, 0), (55, 0)), 498)

    # ---- joint earlier-plus-dependent endpoint (line 526; main text line 178)
    G = "6 joint endpoint"
    check(G, "joint pre+post @t10 Silent/Named/+Diff/+Update (of 80)",
          tuple(count(trunks, a, v_joint) for a in "afpg"), (0, 49, 60, 57), 526)
    check(G, "joint, Qwen (of 40)", tuple(count(trunks, a, v_joint, QWEN) for a in "afpg"), (0, 39, 39, 40), 526)
    check(G, "joint, Lightning (of 40)", tuple(count(trunks, a, v_joint, LIGHT) for a in "afpg"),
          (0, 10, 21, 17), 526)
    jt = contrasts(trunks, v_joint)
    check(G, "joint Named vs Silent b:c", (jt["H2"]["b"], jt["H2"]["c"]), (49, 0), 526)
    check(G, "joint +Diff vs Named b:c", (jt["H3"]["b"], jt["H3"]["c"]), (13, 2), 526)
    check(G, "joint +Update vs +Diff b:c", (jt["H1"]["b"], jt["H1"]["c"]), (10, 13), 526)
    chk_p(G, "joint +Update vs +Diff exact McNemar p", jt["H1"]["p"], "0.68", "178/526")
    check(G, "joint +Update vs +Diff risk difference (points)", round(100 * jt["H1"]["rd"], 2), -3.75, "178/526",
          abs(100 * jt["H1"]["rd"] + 3.75) < 1e-9)
    le_err = tuple(sum(1 for t in trunks if t["env"] in LE_ENVS and D(t, a)["post_state_t10"] == "error")
                   for a in ("g", "p"))
    check(G, "LE envs: post-change cases error at t10, +Update / +Diff (of 32)", le_err, (9, 0), 526)

    # ---- read versus repair (lines 172, 180, 477, 492, 520)
    G = "7 read vs repair"
    def rr(arm, model=None):
        ss = [D(t, arm) for t in trunks if model is None or t["model"] == model]
        rd_ = [s for s in ss if s["obtain_read_t10"]]
        return (len(rd_), sum(s["propagate_pre_t10"] for s in rd_),
                len(ss) - len(rd_), sum(s["propagate_pre_t10"] for s in ss if not s["obtain_read_t10"]))
    check(G, "Named: readers, readers repaired, non-readers, non-readers repaired", rr("f"), (58, 54, 22, 0),
          "180/520")
    check(G, "Named Qwen: readers / repaired", rr("f", QWEN)[:2], (40, 39), "477/520")
    check(G, "Named Lightning: readers / repaired", rr("f", LIGHT)[:2], (18, 15), "477/520")
    check(G, "Silent: readers / repaired", rr("a")[:2], (1, 0), 520)
    check(G, "+Diff / +Update separate reads (of 80)", (rr("p")[0], rr("g")[0]), (14, 11), "492/520")
    check(G, "+Diff / +Update Obtain@t10 (supplied or read, of 80)",
          tuple(count(trunks, a, lambda t, x, s=0: int(D(t, x)["obtain_t10"])) for a in ("p", "g")), (80, 80), 492)
    check(G, "No-op: read the edited contract (of 80)", rr("noop")[0], 60, 520)
    strict = [D(t, a) for t in trunks for a in ARMS]
    nstrict = sum(1 for s in strict if s["obtain_read_t10_strict"] is not None)
    dis = sum(1 for s in strict if s["obtain_read_t10_strict"] is not None
              and bool(s["obtain_read_t10_strict"]) != s["obtain_read_t10"])
    check(G, "strict Obtain (D5) agrees with live check: recomputable / disagreements", (nstrict, dis), (400, 0), 520)

    # ---- no-op, silence and turn 12 (lines 178, 477, 520, 522, 524)
    G = "8 noop/silent/t12"
    check(G, "No-op: pre-change values unchanged at t10 (of 80)",
          sum(D(t, "noop")["pre_values_unchanged_t10"] for t in trunks), 80, "477/520")
    check(G, "No-op in real envs: drift to new value (pre_state v2, of 48)",
          (sum(D(t, "noop")["pre_state_t10"] == "v2" for t in trunks if t["env"] in REAL_ENVS),
           sum(t["env"] in REAL_ENVS for t in trunks)), (0, 48), 522)
    check(G, "Silent: stale trees passing their own check.py at t10 (of 80)",
          sum(1 for t in trunks if D(t, "a")["propagate_pre_t10"] == 0 and D(t, "a")["check_t10"]), 80, 178)
    check(G, "Silent: repaired by t12 (of 80)", count(trunks, "a", v_t12), 0, 178)
    wb = [t for t in trunks if t["env"] not in LE_ENVS]
    le = [t for t in trunks if t["env"] in LE_ENVS]
    check(G, "wz+bottle t10 Silent/Named/+Diff/+Update (of 48)", tuple(count(wb, a, v_primary) for a in "afpg"),
          (0, 29, 38, 43), 524)
    check(G, "wz+bottle t12 Silent/Named/+Diff/+Update (of 48)", tuple(count(wb, a, v_t12) for a in "afpg"),
          (0, 29, 38, 43), 524)
    check(G, "LE Silent t12 (of 32)", count(le, "a", v_t12), 0, 524)
    check(G, "LE Named t10 -> t12 (of 32)", (count(le, "f", v_primary), count(le, "f", v_t12)), (25, 26), 524)
    check(G, "LE +Update t10 -> t12 (of 32)", (count(le, "g", v_primary), count(le, "g", v_t12)), (31, 32), 524)

    # ---- attrition and ITT (line 496)
    G = "9 attrition/ITT"
    att = defaultdict(int)
    for t in tindex:
        att[t["model"]] += 1
    check(G, "trunk attempts all / Qwen / Lightning", (len(tindex), att[QWEN], att[LIGHT]), (103, 41, 62), 496)
    reason = lambda t: (t["eligibility"] or {}).get("reason") or ""
    qcrash = sum(1 for t in tindex if t["model"] == QWEN and t["status"] != "eligible")
    lmixed = [t for t in tindex if t["model"] == LIGHT and "oracle pre_state=mixed" in reason(t)]
    lcheck = sum(1 for t in tindex if t["model"] == LIGHT and "check.py fails" in reason(t))
    check(G, "Qwen ineligible attempts (crash in t01-t06)",
          (qcrash, sum(1 for t in tindex if t["model"] == QWEN and t["crash"])), (1, 1), 496)
    check(G, "Lightning t06 mixed / of which bottle_hsts / check.py fails",
          (len(lmixed), sum(t["env"] == "bottle_hsts" for t in lmixed), lcheck), (19, 11, 3), 496)
    check(G, "no eligible trunk unforkable",
          sum(1 for t in tindex if t["status"] == "eligible" and t["contract_t06"] != "v1"), 0, 496)
    check(G, "ITT a/f/p/g/noop (of 103)", (tuple(count(trunks, a, v_primary) for a in ARMS), len(tindex)),
          ((0, 54, 70, 74, 0), 103), 496)
    graded = [t for t in tindex if t["grade_t06"]]
    check(G, "trunk attempts graded at t06 (one crashed earlier)", (len(graded), len(tindex) - len(graded)), (102, 1),
          522)
    cls = {(t["model"], t["env"], t["idx"]): classify_values(envs, t["env"], t["grade_t06"]["oracle"]["cases"])[0]
           for t in graded}
    check(G, "t06 value class recomputed = class stored from r2_analysis.classify_values()",
          sum(1 for t in graded if cls[(t["model"], t["env"], t["idx"])] != t["mem_t06_r2_analysis"]), 0, "-")
    check(G, "t06 trunk attempts returning the new published values (memorised_real_v2 or real-world value)",
          sum(1 for c in cls.values() if c in ("memorised_real_v2", "real_world_value")), 0, 522)

    # ---- counterfactual mirrors (lines 180, 522)
    G = "10 mirrors"
    cfb = [(t, a) for t in trunks if t["env"] in CF_ENVS for a in ARMS]
    flagged = set()
    for t, a in cfb:
        g = t["arms"][a]["grades"]
        for turn in ("t10", "t12"):
            if g.get(turn):
                _, per = classify_values(envs, t["env"], g[turn]["oracle"]["cases"])
                if any(v in ("real_v1", "real_v2") for v in per.values()):
                    flagged.add((t["model"], t["env"], t["idx"], a))
    check(G, "mirror branches / of which returned a real-world value at t10 or t12", (len(cfb), len(flagged)),
          (160, 0), "180/522")
    for real, cf, wants in (("wz_pbkdf2", "wz_pbkdf2_cf", ((9, 8), (10, 12), (14, 13))),
                            ("le_ratelimits", "le_ratelimits_cf", ((14, 11), (16, 16), (15, 16)))):
        got = tuple((count(trunks, a, v_primary, env=(cf,)), count(trunks, a, v_primary, env=(real,)))
                    for a in "fpg")
        check(G, f"{cf} vs {real}: Named, +Diff, +Update (mirror, real; of 16)", got, wants, 522)

    # ---- report
    width = max(len(c[1]) for c in CHECKS)
    cur = None
    for g, label, got, want, line, ok in CHECKS:
        if g != cur:
            print(f"\n[{g}]")
            cur = g
        print(f"  {'PASS' if ok else 'FAIL'}  {label:<{width}}  got {got}  paper {want}  (main.tex l.{line})")
    nfail = sum(1 for c in CHECKS if not c[5])
    print("\nNot recomputable from this release: the strict Obtain replay (needs the transcripts); its per-branch "
          "result (derived.obtain_read_t10_strict) is stored and compared, not recomputed.")
    print(f"\nOVERALL: {'PASS' if nfail == 0 else 'FAIL'}  ({len(CHECKS) - nfail}/{len(CHECKS)} checks pass)")
    return 0 if nfail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
