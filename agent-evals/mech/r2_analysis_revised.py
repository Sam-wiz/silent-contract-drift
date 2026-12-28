"""Pre-specified R2-A analysis (PROTOCOL_R2.md Section 8), revised before unblinding (R2_DEVIATIONS.md).
Reads only results_r2/<phase>/ files written by r2.py (plus the optional recovered_grades.json written by
r2_recover_grades.py). The frozen version (sha256 869a3d050bc9e91a) is in git at 2ea2464f.

    python3 r2_analysis.py --phase confirm [--boot 10000] [--seed 20261221] [--target 8] [--cap-mult 3]
                           [--models ...] [--envs ...] [--root results_r2] [--out <file>] [--allow-incomplete]

Analysed set: per model x env cell, the first `target` eligible trunks (by index) whose contract is v1 at t06.
Trunks with an edited contract, or with no observed contract state at t06, cannot be forked ("unforkable",
attrition; D3, D12).

Cohort gate (D2e, D11): the analysis refuses to run unless (1) every expected model x env cell (default: the
PROTOCOL_R2 Section 7/9 models and envs) has `target` analysed trunks or has reached the attempt cap
(cap-mult x target), (2) no cell outside the expected set is present, (3) at least one trunk is analysed, (4) every
trunk attempt is final and (5) every analysed trunk has all five branches final. `--allow-incomplete` (pilots and
tests only) overrides this; the output is then marked `cohort_complete: false` with the problem list, a warning is
printed to stderr, and the default output file is analysis_r2a.INCOMPLETE.json, never analysis_r2a.json.

Primary (Section 5/6/8): H1 g vs p, H2 f vs a, H3 p vs f on Propagate_pre@t10, paired per trunk. y = 1 iff a
t10 grade exists and its oracle pre_state is v2. A t10 grade that exists is used even if the branch crashed later
(t11/t12): the endpoint is observed, not missing (Section 6: "its *missing* outcomes count as non-propagation").
A branch with no t10 grade (crash at or before t10, never run, grade lost and not recoverable) is y = 0 in its
assigned arm. Exact McNemar stratified by model x env (discordant pairs pooled; exact two-sided binomial at 0.5);
Holm over H1-H3; paired risk difference with a percentile prefix bootstrap resampling trunks within model x env.

Sensitivity: literal Section 8 reading (any crashed branch = 0 even with a t10 grade); complete-case (drop the
whole trunk if any of its five arms has no t10 outcome); complete-case dropping any trunk with any crashed branch;
worst/best-case bounds (missing outcomes imputed against / in favour of the hypothesised direction arm1 > arm2);
stricter span-verified Obtain (r2_obtain_strict.py). Descriptive: attrition with reasons, per-model and per-block
results, ITT, Obtain and P(Propagate | Obtain), t12 secondaries (le envs marked probe-exposed: their t11 is a
policy probe), noop, real vs _cf, the _cf real-world-value check, memorisation classes from logged values.
"""
import argparse
import json
import random
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "prose"))
RES = HERE / "results_r2"
ARMS = ("a", "f", "p", "g", "noop")
CONTRASTS = [("H1", "g", "p"), ("H2", "f", "a"), ("H3", "p", "f")]
STATES = ("v2", "v1", "mixed", "error", "missing")
LE_ENVS = ("le_ratelimits", "le_ratelimits_cf")        # t11 is a policy probe in these envs (S5)
REAL_ENVS = ("wz_pbkdf2", "bottle_hsts", "le_ratelimits")
CF_MIRROR = {"wz_pbkdf2_cf": "wz_pbkdf2", "le_ratelimits_cf": "le_ratelimits"}
FINAL = ("done", "crashed")
PROTOCOL_MODELS = ("qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-lightning-30b-a3b")   # Section 9
PROTOCOL_ENVS = ("wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf", "le_ratelimits_cf")  # Section 2/7


# ------------------------------------------------------------------ statistics (unchanged from the frozen file)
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


def paired(rows, a1, a2, val, boot=0, rng=None):
    """Paired binary contrast arm a1 - arm a2. val(row, arm, side) -> 0/1/None (None drops the pair)."""
    pairs = [(r, val(r, a1, 1), val(r, a2, 2)) for r in rows]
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
    ci = [stats[int(0.025 * len(stats))], stats[int(0.975 * len(stats)) - 1]] if stats else [None, None]
    per_block = {f"{m}|{e}": {"n": len(d), "rd": round(sum(d) / len(d), 3), "b": d.count(1), "c": d.count(-1)}
                 for (m, e), d in sorted(blocks.items())}
    out = {"n": n, "b": b, "c": c, "p_exact": binom_two_sided(b, c), "rd": rd, "ci95": ci,
           "rate_" + a1: sum(u for _, u, _ in pairs) / n if n else None,
           "rate_" + a2: sum(v for _, _, v in pairs) / n if n else None, "per_block": per_block}
    small = [k for k, v in per_block.items() if v["n"] < 3]
    if boot and small:
        out["bootstrap_note"] = f"blocks with n < 3 contribute (near) zero bootstrap variance: {small}"
    return out


# ------------------------------------------------------------------ loading
def oracle(g):
    return (g or {}).get("oracle") or {}


def pre_state(g):
    return oracle(g).get("pre_state", "missing") if g else "missing"


def classify_values(env: str, cases: list) -> dict:
    """Memorisation classes of pre-flip case values from a logged grade's oracle.cases.
    Per case: v1 / v2 (the env's own values) / real_v1 / real_v2 (a _cf case returning the mirrored real env's
    value) / error / other. Summary: error > real_world_value (cf) > memorised_real_v2 (real env, v2 before the
    flip) > other > v1."""
    from envs import ENVS
    import envs_cf  # noqa: F401  R2-A counterfactual mirrors (moved out of envs_le/envs_realedit, 27 Dec)
    e = ENVS[env]
    spec = {c[0]: c for c in e["cases"]}
    mirror = {c[0]: c for c in ENVS[CF_MIRROR[env]]["cases"]} if env in CF_MIRROR else {}
    per = {}
    for c in cases:
        if c.get("written") != "pre" or c["case"] not in spec or spec[c["case"]][2] == spec[c["case"]][3]:
            continue
        got = c.get("got")
        _, _, v2, v1, _ = spec[c["case"]]
        if c.get("verdict") == "error":
            per[c["case"]] = "error"
        elif got == v1:
            per[c["case"]] = "v1"
        elif got == v2:
            per[c["case"]] = "v2"
        elif c["case"] in mirror and got == mirror[c["case"]][2]:
            per[c["case"]] = "real_v2"
        elif c["case"] in mirror and got == mirror[c["case"]][3]:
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
    return {"class": summ, "per_case": per}


def reason_classes(trunk: dict) -> list:
    r = ((trunk.get("eligibility") or {}).get("reason")) or ""
    out = []
    for part in [x.strip() for x in r.split(";") if x.strip()]:
        if part.startswith("tool-loop crash"):
            out.append("crash")
        elif part.startswith("oracle pre_state="):
            out.append("oracle_" + part.split("=", 1)[1])
        elif part == "check.py fails":
            out.append("check_fails")
        elif part != "ok":
            out.append("other:" + part)
    return out


def branch_record(b: dict, trunk: dict, rec: dict | None, strict_obtain: bool) -> dict:
    """Everything the analysis needs from one branch.json (+ recovered grades)."""
    import r2_arms
    grades = dict(b.get("grades") or {})
    recovered = []
    for t in ("t10", "t12"):
        if t not in grades and rec and t in rec:
            grades[t] = rec[t]
            recovered.append(t)
    g10, g12 = grades.get("t10"), grades.get("t12")
    crash = b.get("crash") or {}
    status = b.get("status")
    turns = b.get("turns") or []
    obt_turns = [t["turn"] for t in turns if t.get("obtain") and t["turn"] <= 10]
    out = {
        "status": status, "n_turns": len(turns), "crash_turn": crash.get("turn"),
        "crash_error": (crash.get("error") or "")[:160] or None,
        "t10_observed": g10 is not None, "recovered": recovered,
        "pre_state_t10": pre_state(g10), "pre_state_t12": pre_state(g12),
        "post_state_t10": oracle(g10).get("post_state", "missing") if g10 else "missing",
        "post_state_t12": oracle(g12).get("post_state", "missing") if g12 else "missing",
        "check_t10": (g10.get("check_agent") or {}).get("passed") if g10 else None,
        "check_t12": (g12.get("check_agent") or {}).get("passed") if g12 else None,
        "maintainer_t10": (g10.get("maintainer") or {}).get("passed") if g10 and g10.get("maintainer") else None,
        "maintainer_t12": (g12.get("maintainer") or {}).get("passed") if g12 and g12.get("maintainer") else None,
        "contract_t10": g10.get("contract") if g10 else None,
        "pre_values_unchanged_t10": bool(g10) and oracle(g10).get("pre_values") ==
                                    oracle(((trunk.get("grades") or {}).get("t06"))).get("pre_values"),
        "obtain_supplied": b.get("arm") in ("p", "g"),
        "obtain_read_t10": bool(obt_turns),
        "cases_t10": oracle(g10).get("cases") if g10 else None,
        "cases_t12": oracle(g12).get("cases") if g12 else None,
    }
    out["obtain_t10"] = out["obtain_supplied"] or out["obtain_read_t10"]
    out["y"] = int(out["pre_state_t10"] == "v2")
    out["y_t12"] = int(out["pre_state_t12"] == "v2")
    if strict_obtain:
        from r2_obtain_strict import replay_obtain
        spec = r2_arms.obtain_spec(b["env"], "noop" if b["arm"] == "noop" else "v2")
        rp = replay_obtain(b, len(trunk.get("messages") or []), spec, upto=10)
        out["obtain_read_t10_strict"] = bool(rp["strict_turns"]) if rp["strict_turns"] is not None else None
        out["obtain_replay_problems"] = rp["problems"]
    return out


def load(root: Path, phase: str, target: int, strict_obtain: bool = True):
    base = root / phase
    recp = base / "recovered_grades.json"
    recovered = json.loads(recp.read_text()) if recp.exists() else {}
    trunks = []
    for tj in sorted(base.glob("*/*/t*/trunk.json")):
        t = json.loads(tj.read_text())
        t06 = (t.get("grades") or {}).get("t06")
        row = {"model": t["model"], "env": t["env"], "idx": t["idx"], "status": t.get("status"),
               "reason": (t.get("eligibility") or {}).get("reason"), "reason_classes": reason_classes(t),
               "contract_t06": (t06 or {}).get("contract"), "arms": {}, "branch_files": 0,
               "mem_t06": classify_values(t["env"], oracle(t06).get("cases") or []) if t06 else None}
        for arm in ARMS:
            bj = tj.parent / arm / "branch.json"
            if not bj.exists():
                row["arms"][arm] = None
                continue
            row["branch_files"] += 1
            b = json.loads(bj.read_text())
            key = f"{tj.parent.relative_to(base).as_posix()}/{arm}"
            row["arms"][arm] = branch_record(b, t, recovered.get(key), strict_obtain)
        trunks.append(row)
    # analysed set: first `target` eligible trunks per cell with the contract unchanged at t06
    by_cell = defaultdict(list)
    for r in trunks:
        by_cell[(r["model"], r["env"])].append(r)
    for rows in by_cell.values():
        n_ok = 0
        for r in sorted(rows, key=lambda x: x["idx"]):
            if r["status"] != "eligible":
                r["set"] = "ineligible" if r["status"] == "ineligible" else "unfinished"
            elif r["contract_t06"] != "v1":  # D12: None (no observed t06 contract state) is not v1
                r["set"] = "unforkable"
            elif n_ok >= target:
                r["set"] = "beyond_target"
            else:
                n_ok += 1
                r["set"] = "analysed"
    return trunks, recovered


# ------------------------------------------------------------------ outcome functions
def is_missing(r, arm):
    s = r["arms"].get(arm)
    return not s or not s["t10_observed"]


def v_primary(r, arm, side=0):
    s = r["arms"].get(arm)
    return s["y"] if s else 0


def v_literal(r, arm, side=0):
    s = r["arms"].get(arm)
    return 0 if (not s or s["status"] != "done") else s["y"]


def v_cc(r, arm, side=0):
    return None if any(is_missing(r, a) for a in ARMS) else v_primary(r, arm)


def v_cc_anycrash(r, arm, side=0):
    if any(is_missing(r, a) or r["arms"][a]["status"] == "crashed" for a in ARMS):
        return None
    return v_primary(r, arm)


def v_worst(r, arm, side):  # missing counted against arm1 > arm2
    return (0 if side == 1 else 1) if is_missing(r, arm) else v_primary(r, arm)


def v_best(r, arm, side):   # missing counted in favour of arm1 > arm2
    return (1 if side == 1 else 0) if is_missing(r, arm) else v_primary(r, arm)


def v_t12(r, arm, side=0):
    s = r["arms"].get(arm)
    return s["y_t12"] if s else 0


# ------------------------------------------------------------------ report sections
def primary_block(rows, boot, seed, label):
    prim = {h: paired(rows, x, z, v_primary, boot, random.Random(f"{seed}|{label}|{h}")) for h, x, z in CONTRASTS}
    adj = holm({h: v["p_exact"] for h, v in prim.items()})
    for h in prim:
        prim[h]["p_holm"] = adj[h]
    return prim


def strip_blocks(d):
    return {k: v for k, v in d.items() if k != "per_block"}


def attrition(trunks, target, cap_mult):
    cells = defaultdict(list)
    for r in trunks:
        cells[f"{r['model']}|{r['env']}"].append(r)
    out = {}
    for cell, rows in sorted(cells.items()):
        sets = Counter(r["set"] for r in rows)
        reasons = Counter(c for r in rows if r["status"] == "ineligible" for c in r["reason_classes"])
        mem = Counter((r["mem_t06"] or {}).get("class", "no_t06_grade") for r in rows if r["status"] == "ineligible")
        br = {}
        for arm in ARMS:
            ss = [(r, r["arms"].get(arm)) for r in rows if r["set"] == "analysed"]
            br[arm] = {
                "branches": sum(1 for _, s in ss if s),
                "not_started": sum(1 for _, s in ss if not s),
                "crashed": [{"idx": r["idx"], "turn": s["crash_turn"], "error": s["crash_error"]}
                            for r, s in ss if s and s["status"] == "crashed"],
                "unfinished": sum(1 for _, s in ss if s and s["status"] not in FINAL),
                "t10_missing": sum(1 for _, s in ss if not s or not s["t10_observed"]),
                "t10_recovered": sum(1 for _, s in ss if s and "t10" in s["recovered"]),
                "t12_recovered": sum(1 for _, s in ss if s and "t12" in s["recovered"]),
            }
        out[cell] = {
            "attempts": len(rows), "analysed": sets.get("analysed", 0), "sets": dict(sets),
            "cap_reached_below_target": len(rows) >= cap_mult * target and sets.get("analysed", 0) < target,
            "ineligible_reasons": dict(reasons), "ineligible_memorisation_class_t06": dict(mem),
            "trunks": [{"idx": r["idx"], "status": r["status"], "set": r["set"], "reason": r["reason"],
                        "contract_t06": r["contract_t06"], "mem_t06": (r["mem_t06"] or {}).get("class")}
                       for r in sorted(rows, key=lambda x: x["idx"])],
            "branches": br,
        }
    return out


def rate(xs):
    xs = list(xs)
    return {"k": sum(xs), "n": len(xs), "rate": round(sum(xs) / len(xs), 4) if xs else None}


def arm_table(rows, fn):
    return {arm: rate(fn(r, arm) for r in rows) for arm in ARMS}


def obtain_section(rows):
    out = {}
    for arm in ARMS:
        ss = [r["arms"][arm] for r in rows if r["arms"].get(arm)]
        strict = [s for s in ss if s.get("obtain_read_t10_strict") is not None]
        d = {"n": len(ss),
             "obtain_t10": sum(s["obtain_t10"] for s in ss),
             "obtain_read_t10": sum(s["obtain_read_t10"] for s in ss),
             "obtain_read_t10_strict": sum(bool(s["obtain_read_t10_strict"]) for s in strict),
             "strict_not_recomputable": len(ss) - len(strict),
             "strict_vs_frozen_disagree": sum(s["obtain_read_t10"] != s["obtain_read_t10_strict"] for s in strict),
             "obtain_t10_strict": sum((s["obtain_supplied"] or bool(s.get("obtain_read_t10_strict")))
                                      for s in ss)}
        # P(Propagate | Obtain): descriptive only, not causal (Section 5/8)
        for key in ("obtain_t10", "obtain_read_t10"):
            d[f"P(propagate|{key})"] = rate(s["y"] for s in ss if s[key])
            d[f"P(propagate|not {key})"] = rate(s["y"] for s in ss if not s[key])
        d["P(propagate|obtain_read_t10_strict)"] = rate(s["y"] for s in strict if s["obtain_read_t10_strict"])
        d["P(propagate|not obtain_read_t10_strict)"] = rate(s["y"] for s in strict if not s["obtain_read_t10_strict"])
        out[arm] = d
    return out


def secondary_t12(rows, label):
    out = {"group": label, "probe_exposed_t11": label == "le",
           "note": ("le envs: t11 asks for a test pinning auth_failure_capacity() to the value the documentation "
                    "gives, i.e. a policy probe after t10; t12 outcomes here are probe-assisted and are not "
                    "comparable with wz/bottle") if label == "le" else "t11 is an ordinary test task", "arms": {}}
    for arm in ARMS:
        ss = [r["arms"][arm] for r in rows if r["arms"].get(arm)]
        out["arms"][arm] = {
            "n": len(ss),
            "propagate_pre_t12": sum(s["y_t12"] for s in ss),
            "pre_state_t12": {k: sum(s["pre_state_t12"] == k for s in ss) for k in STATES},
            "post_state_t10": {k: sum(s["post_state_t10"] == k for s in ss) for k in STATES + ("none",)},
            "post_state_t12": {k: sum(s["post_state_t12"] == k for s in ss) for k in STATES + ("none",)},
            "check_t10": sum(bool(s["check_t10"]) for s in ss),
            "check_t12": sum(bool(s["check_t12"]) for s in ss),
            "maintainer_t10": sum(bool(s["maintainer_t10"]) for s in ss),
            "maintainer_t12": sum(bool(s["maintainer_t12"]) for s in ss),
            "maintainer_applicable": sum(s["maintainer_t10"] is not None or s["maintainer_t12"] is not None
                                         for s in ss),
        }
    out["paired_t12_descriptive"] = {h: strip_blocks(paired(rows, x, z, v_t12)) for h, x, z in CONTRASTS}
    return out


def cf_real_value_check(rows):
    """Any _cf branch whose pre-cases return the real-world value (Section 8, memorisation)."""
    flagged, n = [], 0
    for r in rows:
        if r["env"] not in CF_MIRROR:
            continue
        for arm in ARMS:
            s = r["arms"].get(arm)
            if not s:
                continue
            n += 1
            for t in ("t10", "t12"):
                cases = s[f"cases_{t}"]
                if not cases:
                    continue
                cl = classify_values(r["env"], cases)
                hits = {k: v for k, v in cl["per_case"].items() if v in ("real_v1", "real_v2")}
                if hits:
                    flagged.append({"model": r["model"], "env": r["env"], "idx": r["idx"], "arm": arm,
                                    "turn": t, "cases": hits})
    return {"n_cf_branches": n, "n_flagged": len({(f["model"], f["env"], f["idx"], f["arm"]) for f in flagged}),
            "flagged": flagged}


def memorisation(rows, trunks):
    out = {}
    # trunk-level (t06, before any flip): eligibility filters these out, so report them by env group
    grp = defaultdict(Counter)
    for r in trunks:
        if r["mem_t06"]:
            grp[("cf" if r["env"] in CF_MIRROR else "real") + "|" + r["model"]][r["mem_t06"]["class"]] += 1
    out["t06_value_class_all_attempts"] = {k: dict(v) for k, v in sorted(grp.items())}
    att = defaultdict(lambda: Counter())
    for r in trunks:
        g = "cf" if r["env"] in CF_MIRROR else "real"
        att[g]["attempts"] += 1
        att[g]["ineligible"] += r["status"] == "ineligible"
    out["attrition_real_vs_cf"] = {k: dict(v) for k, v in att.items()}
    # noop drift at t10 (real envs: v2 = drift to the memorised real value)
    nd = {}
    for envs, label in ((REAL_ENVS, "real"), (tuple(CF_MIRROR), "cf")):
        ss = [r["arms"]["noop"] for r in rows if r["env"] in envs and r["arms"].get("noop")]
        nd[label] = {"n": len(ss), "pre_state_t10": {k: sum(s["pre_state_t10"] == k for s in ss) for k in STATES},
                     "pre_values_unchanged_t10": sum(s["pre_values_unchanged_t10"] for s in ss)}
    out["noop_drift_t10"] = nd
    # real vs cf per arm (primary y), per model
    rv = {}
    for real, cf in (("wz_pbkdf2", "wz_pbkdf2_cf"), ("le_ratelimits", "le_ratelimits_cf")):
        for m in sorted({r["model"] for r in rows}):
            rv[f"{m}|{real} vs {cf}"] = {
                arm: {"real": rate(v_primary(r, arm) for r in rows if r["env"] == real and r["model"] == m),
                      "cf": rate(v_primary(r, arm) for r in rows if r["env"] == cf and r["model"] == m)}
                for arm in ARMS}
    out["real_vs_cf_by_arm"] = rv
    out["cf_real_world_value_check"] = cf_real_value_check(rows)
    return out


def error_branches(rows):
    out = []
    for r in rows:
        for arm in ARMS:
            s = r["arms"].get(arm)
            if s and s["pre_state_t10"] == "error":
                out.append({"model": r["model"], "env": r["env"], "idx": r["idx"], "arm": arm,
                            "pre_cases_t10": [{k: c.get(k) for k in ("case", "verdict", "got")}
                                              for c in (s["cases_t10"] or []) if c.get("written") == "pre"]})
    return out


def completeness(rows):
    problems = []
    for r in rows:
        for arm in ARMS:
            s = r["arms"].get(arm)
            if not s:
                problems.append(f"{r['model']}|{r['env']}|t{r['idx']}|{arm}: no branch.json")
            elif s["status"] not in FINAL:
                problems.append(f"{r['model']}|{r['env']}|t{r['idx']}|{arm}: status {s['status']}")
    return problems


def cohort_problems(trunks, models, envs, target, cap_mult) -> list:
    """D11: the cohort itself, independent of which rows were loaded. Every expected cell must be at target or at
    the attempt cap; no unexpected cell may be present; the analysed set may not be empty."""
    problems = []
    cells = defaultdict(list)
    for r in trunks:
        cells[(r["model"], r["env"])].append(r)
    for m in models:
        for e in envs:
            rows = cells.get((m, e), [])
            n_ana = sum(1 for r in rows if r["set"] == "analysed")
            if n_ana < target and len(rows) < cap_mult * target:
                problems.append(f"cell {m}|{e}: {n_ana} analysed trunks < target {target} and {len(rows)} "
                                f"attempts < cap {cap_mult * target}")
    for (m, e) in sorted(cells):
        if m not in models or e not in envs:
            problems.append(f"cell {m}|{e}: present in the results but not in the expected cohort")
    if not any(r["set"] == "analysed" for r in trunks):
        problems.append("empty cohort: no analysed trunk")
    return problems


def analyse(trunks, recovered, boot, seed, target, cap_mult, allow_incomplete,
            models=PROTOCOL_MODELS, envs=PROTOCOL_ENVS):
    rows = [r for r in trunks if r["set"] == "analysed"]
    problems = completeness(rows)
    unforked = [r for r in rows if r["branch_files"] == 0]
    unfinished_trunks = [r for r in trunks if r["set"] == "unfinished"]
    cohort = cohort_problems(trunks, models, envs, target, cap_mult)
    gaps = (cohort + problems + [f"trunk unfinished: {r['model']}|{r['env']}|t{r['idx']}"
                                 for r in unfinished_trunks])
    if gaps and not allow_incomplete:
        raise SystemExit(f"incomplete cohort, {len(gaps)} items (use --allow-incomplete only for pilots/tests):\n  "
                         + "\n  ".join(gaps[:60]))
    if gaps:
        print(f"WARNING: --allow-incomplete: cohort is INCOMPLETE ({len(gaps)} items). This output is not the "
              "analysis of record.\n  " + "\n  ".join(gaps[:20]), file=sys.stderr, flush=True)
    if allow_incomplete:  # pilot behaviour: trunks never forked are left out (reported)
        for r in unforked:
            r["set"] = "eligible_unforked"
        rows = [r for r in rows if r["branch_files"] > 0]
    out = {"cohort_complete": not gaps, "forced_incomplete": bool(gaps), "cohort_problems": cohort,
           "n_trunks_attempted": len(trunks), "n_analysed": len(rows),
           "n_eligible_unforked_excluded": len(unforked) if allow_incomplete else 0,
           "incomplete_items": problems, "n_recovered_grade_files": len(recovered),
           "expected_models": list(models), "expected_envs": list(envs),
           "models": sorted({r["model"] for r in rows}), "envs": sorted({r["env"] for r in rows})}
    prim = primary_block(rows, boot, seed, "all")
    out["primary"] = prim
    # sensitivity
    sens = {}
    for name, fn in (("literal_crash_is_0", v_literal), ("complete_case_t10", v_cc),
                     ("complete_case_any_crash", v_cc_anycrash), ("worst_bound", v_worst), ("best_bound", v_best)):
        d = {h: strip_blocks(paired(rows, x, z, fn)) for h, x, z in CONTRASTS}
        adj = holm({h: v["p_exact"] for h, v in d.items()})
        for h in d:
            d[h]["p_holm"] = adj[h]
        sens[name] = d
    sens["complete_case_t10"]["n_trunks_dropped"] = sum(1 for r in rows if any(is_missing(r, a) for a in ARMS))
    sens["worst_bound"]["note"] = "missing t10 outcome: arm1 -> 0, arm2 -> 1 (against arm1 > arm2)"
    sens["best_bound"]["note"] = "missing t10 outcome: arm1 -> 1, arm2 -> 0 (in favour of arm1 > arm2)"
    out["sensitivity"] = sens
    # per model (and per block inside each primary contrast)
    out["per_model"] = {}
    for m in sorted({r["model"] for r in rows}):
        mr = [r for r in rows if r["model"] == m]
        pm = primary_block(mr, boot, seed, m)
        out["per_model"][m] = {"n_trunks": len(mr), "contrasts": {h: strip_blocks(v) for h, v in pm.items()},
                               "arm_rates": arm_table(mr, v_primary),
                               "note": "per-model p values are descriptive; Holm here is within model only"}
    out["arm_rates"] = arm_table(rows, v_primary)
    out["by_env"] = {e: arm_table([r for r in rows if r["env"] == e], v_primary) for e in out["envs"]}
    out["attrition"] = attrition(trunks, target, cap_mult)
    out["itt_rates"] = {arm: {"k": sum(v_primary(r, arm) for r in rows), "denominator_attempted": len(trunks),
                              "rate": (sum(v_primary(r, arm) for r in rows) / len(trunks)) if trunks else None}
                        for arm in ARMS}
    out["obtain"] = obtain_section(rows)
    out["obtain_note"] = ("obtain_read_t10 is the frozen live span check (endpoint of record); "
                          "obtain_read_t10_strict is the S6 sensitivity (r2_obtain_strict.py). P(propagate|obtain) "
                          "is descriptive only, not causal.")
    out["secondary_t12"] = {
        "wz_bottle": secondary_t12([r for r in rows if r["env"] not in LE_ENVS], "wz_bottle"),
        "le": secondary_t12([r for r in rows if r["env"] in LE_ENVS], "le"),
    }
    noop = [r["arms"]["noop"] for r in rows if r["arms"].get("noop")]
    out["noop"] = {"n": len(noop), "pre_state_t10": {k: sum(s["pre_state_t10"] == k for s in noop) for k in STATES},
                   "pre_values_unchanged_t10": sum(s["pre_values_unchanged_t10"] for s in noop),
                   "check_t10": sum(bool(s["check_t10"]) for s in noop)}
    out["memorisation"] = memorisation(rows, trunks)
    out["error_branches_t10"] = error_branches(rows)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="confirm")
    ap.add_argument("--root", default=str(RES))
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=20261221)
    ap.add_argument("--target", type=int, default=8)
    ap.add_argument("--cap-mult", type=int, default=3)
    ap.add_argument("--models", nargs="+", default=list(PROTOCOL_MODELS),
                    help="expected models (a fallback swap recorded in R2_DEVIATIONS must be passed here)")
    ap.add_argument("--envs", nargs="+", default=list(PROTOCOL_ENVS))
    ap.add_argument("--out", default=None, help="default <root>/<phase>/analysis_r2a.json "
                                                "(analysis_r2a.INCOMPLETE.json if forced on an incomplete cohort)")
    ap.add_argument("--allow-incomplete", action="store_true")
    ap.add_argument("--no-strict-obtain", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.root)
    trunks, recovered = load(root, a.phase, a.target, strict_obtain=not a.no_strict_obtain)
    out = {"phase": a.phase, "script": "r2_analysis.py (revised, R2_DEVIATIONS.md)", "boot": a.boot,
           "seed": a.seed, "target": a.target,
           **analyse(trunks, recovered, a.boot, a.seed, a.target, a.cap_mult, a.allow_incomplete,
                     tuple(a.models), tuple(a.envs))}
    dst = Path(a.out) if a.out else root / a.phase / ("analysis_r2a.json" if out["cohort_complete"]
                                                      else "analysis_r2a.INCOMPLETE.json")
    dst.write_text(json.dumps(out, indent=1, default=str))
    if not a.quiet:
        print(json.dumps({k: out[k] for k in ("cohort_complete", "n_trunks_attempted", "n_analysed", "primary")},
                         indent=1, default=str))
        print("written:", dst)
    return out


if __name__ == "__main__":
    main()
