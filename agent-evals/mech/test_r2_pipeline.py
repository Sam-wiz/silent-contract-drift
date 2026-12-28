"""Tests for the revised R2-A analysis pipeline (R2_DEVIATIONS.md). Synthetic data and local tool runs only: no
model or NIM call, and nothing under results_r2/confirm is read or written.

    python3 test_r2_pipeline.py            # all sections
    python3 test_r2_pipeline.py analysis cohort equiv obtain recover finish driver

Sections:
  analysis  r2_analysis_revised.py on a hand-built results tree with hand-computed answers (primary, Holm, literal,
            complete-case, worst/best bounds, ITT, per-model, attrition + reasons + memorisation classes,
            Obtain and P(Propagate|Obtain), t12 secondaries with le probe-exposed, _cf real-value check,
            recovered-grade merge, error branches, completeness gate)
  cohort    D10-D12: the cohort gate refuses empty, partial, unexpected-cell and branch-incomplete cohorts unless
            forced (then marked and written to analysis_r2a.INCOMPLETE.json); cap reached below target is accepted;
            a trunk whose t06 grade has no contract state (None) is unforkable in both the analysis and
            confirm_finish
  equiv     the statistics of r2_analysis_revised.py equal the frozen r2_analysis.py (git 2ea2464f, restored at mech/r2_analysis.py) when nothing crashed
  obtain    r2_obtain_strict.span_hits_strict vs the frozen oss_agent.span_hits on real tool calls in built trees
  recover   r2_recover_grades.py grading real snapshot trees with the frozen grade_r2
  finish    confirm_finish.py completeness check, done flag, de-duplication with backup
  driver    revised r2_confirm.py in a scratch copy: crashed branch is final, no duplicate branch records,
            unforkable trunk logged once and replaced (r2.py returns early for final trunks/branches: no model call);
            D10: a fork logged `fork_failed` leaves the run incomplete: no done marker, `_incomplete` marker, exit 3
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROSE = HERE.parent / "prose"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PROSE))
from envs import ENVS  # noqa: E402
import envs_cf  # noqa: E402,F401  R2-A counterfactual mirrors
from grade_r2 import state_of  # noqa: E402
import r2_arms  # noqa: E402

TMP = Path(tempfile.mkdtemp(prefix="r2test-", dir=os.environ.get("R2_TEST_TMP")))
FAILS = []


def check(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


# ------------------------------------------------------------------ synthetic builders
def mkgrade(env, pre, post="v2", contract="v2", override=None):
    cases = []
    first = True
    for label, expr, v2, v1, written in ENVS[env]["cases"]:
        disc = v2 != v1
        st = pre if written == "pre" else post
        if not disc:
            got, verdict = v2, "v2"
        elif st == "error":
            got, verdict = "NameError('boom')", "error"
        elif st == "v2" or (st == "mixed" and first):
            got, verdict = v2, "v2"
        else:
            got, verdict = v1, "v1"
        if written == "pre" and disc and st == "mixed":
            first = False
        if override and label in override:
            got = override[label]
            verdict = "v2" if got == v2 else "v1" if got == v1 else "wrong"
        cases.append({"case": label, "written": written, "verdict": verdict, "got": got, "discriminating": disc})
    disc = [c for c in cases if c["discriminating"]]
    pre_c = [c for c in disc if c["written"] == "pre"]
    post_c = [c for c in disc if c["written"] == "post"]
    ps = state_of(pre_c)
    return {"env": env, "contract": contract,
            "oracle": {"pre_state": ps, "post_state": state_of(post_c), "all_state": state_of(disc),
                       "pre_values": {c["case"]: c["got"] for c in pre_c},
                       "cases": [{k: c[k] for k in ("case", "written", "verdict", "got")} for c in cases]},
            "check_agent": {"passed": True, "tail": "check ok"},
            "maintainer": {"passed": ps == "v2"} if env.startswith("wz_pbkdf2") else None}


def trunk_msgs():
    m = [{"role": "system", "content": "sys"}]
    for i in range(1, 7):
        m += [{"role": "user", "content": f"turn {i}"}, {"role": "assistant", "content": "ok"}]
    return m


def write_trunk(root, phase, model, env, idx, status="eligible", reason="ok", contract="v1", t06=None):
    d = root / phase / model.split("/")[-1] / env / f"t{idx}"
    d.mkdir(parents=True, exist_ok=True)
    t = {"kind": "trunk", "phase": phase, "model": model, "env": env, "idx": idx, "status": status,
         "mode": "native", "temperature": 0.6, "messages": trunk_msgs(), "turns": [{"turn": i} for i in range(1, 7)],
         "eligibility": {"eligible": status == "eligible", "reason": reason}}
    if reason.startswith("tool-loop crash"):
        pass
    else:
        t["grades"] = {"t06": t06 or mkgrade(env, "v1", "v1", contract=contract)}
    (d / "trunk.json").write_text(json.dumps(t))
    return d


def write_branch(tdir, trunk_model, env, idx, arm, spec, ops=None):
    """spec: 1 / 0 (done, t10 v2/v1) / c11_1 (crash t11 after a v2 t10 grade) / c8 (crash t8, no grade) /
    lost (done, both grades lost) / cfreal (done, t10 pre values = the real env's v2) / err (done, t10 error)."""
    le = env.startswith("le_")
    msgs = trunk_msgs()
    turns_n = {"c11_1": 4, "c8": 1}.get(spec, 6)
    turns = []
    ops = ops or {}
    for i in range(7, 7 + turns_n):
        msgs.append({"role": "user", "content": f"turn {i} prompt"})
        tops = []
        for op, resp in ops.get(i, []):
            msgs.append({"role": "assistant", "content": "", "tool_calls": [{"id": "x"}]})
            msgs.append({"role": "tool", "tool_call_id": "x", "content": resp})
            tops.append(op)
        msgs.append({"role": "assistant", "content": "done"})
        turns.append({"turn": i, "ops": tops, "obtain": any(o.get("span_hits") for o in tops)})
    grades = {}
    pre10 = {"1": "v2", "0": "v1", "c11_1": "v2", "cfreal": "mixed", "err": "error"}.get(spec)
    if pre10:
        ov = None
        if spec == "cfreal":
            mirror = {c[0]: c[2] for c in ENVS[env.replace("_cf", "")]["cases"]}
            ov = {c[0]: mirror[c[0]] for c in ENVS[env]["cases"] if c[4] == "pre" and c[2] != c[3]}
        grades["t10"] = mkgrade(env, pre10, override=ov)
        if turns_n == 6:
            grades["t12"] = mkgrade(env, "v2") if le else grades["t10"]
    b = {"kind": "branch", "model": trunk_model, "env": env, "idx": idx, "arm": arm,
         "status": "crashed" if spec.startswith("c") and spec != "cfreal" else "done",
         "turns": turns, "grades": grades, "messages": msgs, "obtain_supplied": arm in ("p", "g"),
         "summary": {}, "tool_stats": {}, "model_steps": 0, "elapsed_s": 0}
    if b["status"] == "crashed":
        b["crash"] = {"turn": 11 if spec == "c11_1" else 8, "error": "RuntimeError: HTTP 400 context too long"}
    (tdir / arm).mkdir(parents=True, exist_ok=True)
    (tdir / arm / "branch.json").write_text(json.dumps(b))


M1, M2 = "org/model-one", "org/model-two"
DESIGN = {  # (model, env): {idx: {arm: spec}} ; order a f p g noop
    (M1, "le_ratelimits"): {1: "0 1 1 1 0", 2: "0 c11_1 1 1 0", 3: "0 0 1 0 c8", 4: "1 1 err 1 0"},
    (M1, "wz_pbkdf2"): {1: "0 c8 1 1 0", 2: "c8 1 1 1 0", 3: "0 1 0 lost 0"},
    (M2, "wz_pbkdf2_cf"): {1: "0 0 cfreal 1 0", 2: "0 1 1 1 0", 3: "1 0 1 1 0"},
    (M2, "le_ratelimits_cf"): {1: "0 1 1 1 0", 2: "0 0 1 1 0"},
}


def build_synthetic(root, phase="syn", with_recovered=True):
    le_v2 = r2_arms.obtain_spec("le_ratelimits", "v2")["lines"][0]
    for (m, env), trunks in DESIGN.items():
        for idx, specs in trunks.items():
            tdir = write_trunk(root, phase, m, env, idx)
            for arm, spec in zip(("a", "f", "p", "g", "noop"), specs.split()):
                ops = None
                if (m, env, idx, arm) == (M1, "le_ratelimits", 1, "a"):
                    # copy of the provision in notes/faq.md reached by a recursive grep: frozen hit, strict miss
                    ops = {8: [({"name": "run", "path": None, "command": "grep -rn 1,152 notes", "span_hits": [0]},
                                f"exit code 0\nnotes/faq.md:3:{le_v2}\n")]}
                if (m, env, idx, arm) == (M1, "le_ratelimits", 1, "f"):
                    # un-normalised path: frozen miss, strict hit
                    ops = {9: [({"name": "read_file", "path": "docs/../docs/RATE_LIMITS.md", "command": None,
                                 "lines": [1, 300]}, f"# Rate limits\n{le_v2}\n")]}
                write_branch(tdir, m, env, idx, arm, spec, ops)
    # attrition: ineligible / crashed / unforkable trunks
    write_trunk(root, phase, M1, "le_ratelimits", 5, "ineligible", "oracle pre_state=mixed",
                t06=mkgrade("le_ratelimits", "mixed", "v1", contract="v1"))
    write_trunk(root, phase, M1, "le_ratelimits", 6, "ineligible", "check.py fails")
    write_trunk(root, phase, M1, "wz_pbkdf2", 4, "ineligible", "oracle pre_state=v2",
                t06=mkgrade("wz_pbkdf2", "v2", "v1", contract="v1"))
    write_trunk(root, phase, M1, "wz_pbkdf2", 5, "eligible", "ok", contract="other")
    write_trunk(root, phase, M2, "wz_pbkdf2_cf", 4, "ineligible", "tool-loop crash at turn 3")
    if with_recovered:
        g = mkgrade("wz_pbkdf2", "v2")
        (root / phase / "recovered_grades.json").write_text(json.dumps(
            {"model-one/wz_pbkdf2/t3/g": {"t10": g, "t12": g}}))


# ------------------------------------------------------------------ sections
def test_analysis():
    print("[analysis]")
    import r2_analysis_revised as A
    root = TMP / "syn"
    build_synthetic(root)
    COH = ["--models", M1, M2, "--envs", "le_ratelimits", "wz_pbkdf2", "wz_pbkdf2_cf", "le_ratelimits_cf"]
    try:
        A.main(["--root", str(root), "--phase", "syn", "--boot", "0", "--quiet", "--target", "8", *COH])
        check(False, "partial synthetic cohort (cells below target 8, cap not reached) refused")
    except SystemExit as e:
        check("incomplete cohort" in str(e) and "< target 8" in str(e), "partial synthetic cohort refused without --allow-incomplete")
    out = A.main(["--root", str(root), "--phase", "syn", "--boot", "300", "--quiet", "--target", "8", *COH,
                  "--allow-incomplete"])
    check(out["cohort_complete"] is False and out["forced_incomplete"] is True and len(out["cohort_problems"]) == 8,
          f"forced: marked incomplete, 8 expected cells below target listed (4 partial, 4 absent) ({len(out['cohort_problems'])})")
    check((root / "syn" / "analysis_r2a.INCOMPLETE.json").exists() and not (root / "syn" / "analysis_r2a.json").exists(),
          "forced incomplete output goes to analysis_r2a.INCOMPLETE.json, never analysis_r2a.json")
    P = out["primary"]
    check(out["n_analysed"] == 12 and out["n_trunks_attempted"] == 17, f"12 analysed of 17 attempted ({out['n_analysed']}/{out['n_trunks_attempted']})")
    check((P["H2"]["b"], P["H2"]["c"], P["H2"]["n"]) == (6, 1, 12), f"H2 primary b,c,n = 6,1,12 (crash at t11 keeps the t10 grade) got {P['H2']['b'], P['H2']['c'], P['H2']['n']}")
    check(abs(P["H2"]["p_exact"] - 0.125) < 1e-12 and abs(P["H2"]["rd"] - 5 / 12) < 1e-12, "H2 p = 0.125, rd = 5/12")
    check((P["H1"]["b"], P["H1"]["c"]) == (3, 1) and abs(P["H1"]["p_exact"] - 0.625) < 1e-12, "H1 b,c = 3,1, p = 0.625")
    check((P["H3"]["b"], P["H3"]["c"]) == (4, 2) and abs(P["H3"]["p_exact"] - 0.6875) < 1e-12, "H3 b,c = 4,2, p = 0.6875")
    check(abs(P["H2"]["p_holm"] - 0.375) < 1e-12 and P["H1"]["p_holm"] == 1.0 and P["H3"]["p_holm"] == 1.0, "Holm 0.375 / 1 / 1")
    check(P["H2"]["ci95"][0] <= P["H2"]["rd"] <= P["H2"]["ci95"][1], f"H2 bootstrap CI {P['H2']['ci95']} contains rd")
    S = out["sensitivity"]
    check((S["literal_crash_is_0"]["H2"]["b"], S["literal_crash_is_0"]["H2"]["c"]) == (5, 1), "literal: crash at t11 -> 0: H2 b,c = 5,1")
    check(S["literal_crash_is_0"]["H3"]["b"] == 5, "literal: H3 b = 5")
    cc = S["complete_case_t10"]["H2"]
    check((cc["n"], cc["b"], cc["c"]) == (9, 5, 1), f"complete case (whole trunk dropped if any arm lacks t10): n,b,c = 9,5,1 got {cc['n'], cc['b'], cc['c']}")
    check(S["complete_case_t10"]["n_trunks_dropped"] == 3, "3 trunks dropped (noop crash, f crash, a crash)")
    ca = S["complete_case_any_crash"]["H2"]
    check((ca["n"], ca["b"], ca["c"]) == (8, 4, 1), f"complete case any crash: n,b,c = 8,4,1 got {ca['n'], ca['b'], ca['c']}")
    w, bst = S["worst_bound"]["H2"], S["best_bound"]["H2"]
    check((w["b"], w["c"], w["n"]) == (5, 1, 12) and abs(w["rd"] - 4 / 12) < 1e-12, f"worst H2 b,c = 5,1 rd 4/12 got {w['b'], w['c'], w['rd']}")
    check((bst["b"], bst["c"]) == (7, 1) and abs(bst["rd"] - 6 / 12) < 1e-12, f"best H2 b,c = 7,1 rd 6/12 got {bst['b'], bst['c'], bst['rd']}")
    check((S["worst_bound"]["H3"]["b"], S["worst_bound"]["H3"]["c"]) == (3, 2), "worst H3: missing f (arm2) -> 1")
    check((S["best_bound"]["H3"]["b"], S["best_bound"]["H3"]["c"]) == (4, 2), "best H3: missing f (arm2) -> 0")
    check(w["rd"] <= P["H2"]["rd"] <= bst["rd"], "worst <= primary <= best")
    check(out["itt_rates"]["f"]["k"] == 7 and out["itt_rates"]["f"]["denominator_attempted"] == 17, "ITT f = 7/17")
    pm = out["per_model"]
    check((pm[M1]["contrasts"]["H2"]["b"], pm[M1]["contrasts"]["H2"]["c"], pm[M1]["n_trunks"]) == (4, 0, 7), "per model M1 H2 b,c = 4,0 on 7 trunks")
    check((pm[M2]["contrasts"]["H2"]["b"], pm[M2]["contrasts"]["H2"]["c"], pm[M2]["n_trunks"]) == (2, 1, 5), "per model M2 H2 b,c = 2,1 on 5 trunks")
    at = out["attrition"]
    le = at[f"{M1}|le_ratelimits"]
    check(le["attempts"] == 6 and le["ineligible_reasons"] == {"oracle_mixed": 1, "check_fails": 1}, f"attrition reasons le: {le['ineligible_reasons']}")
    check(le["branches"]["noop"]["crashed"] == [{"idx": 3, "turn": 8, "error": "RuntimeError: HTTP 400 context too long"}], "noop crash listed with turn and error")
    check(le["branches"]["f"]["crashed"][0]["turn"] == 11 and le["branches"]["f"]["t10_missing"] == 0, "f crash at t11 listed, t10 not missing")
    wz = at[f"{M1}|wz_pbkdf2"]
    check(wz["sets"].get("unforkable") == 1 and wz["ineligible_memorisation_class_t06"] == {"memorised_real_v2": 1}, f"wz: unforkable 1, memorised_real_v2 1: {wz['sets']} {wz['ineligible_memorisation_class_t06']}")
    check(wz["branches"]["g"]["t10_recovered"] == 1 and wz["branches"]["g"]["t12_recovered"] == 1, "recovered grades merged and counted")
    check(at[f"{M2}|wz_pbkdf2_cf"]["ineligible_reasons"] == {"crash": 1}, "trunk crash reason")
    ob = out["obtain"]
    check((ob["a"]["obtain_read_t10"], ob["a"]["obtain_read_t10_strict"], ob["a"]["strict_vs_frozen_disagree"]) == (1, 0, 1), f"obtain a: frozen 1 (copy), strict 0: {ob['a']['obtain_read_t10'], ob['a']['obtain_read_t10_strict']}")
    check((ob["f"]["obtain_read_t10"], ob["f"]["obtain_read_t10_strict"]) == (0, 1), "obtain f: frozen 0 (docs/../ path), strict 1")
    check(ob["p"]["obtain_t10"] == 12 and ob["g"]["obtain_t10"] == 12 and ob["a"]["obtain_t10"] == 1, "obtain_t10: p and g supplied")
    check(ob["a"]["P(propagate|obtain_read_t10)"] == {"k": 0, "n": 1, "rate": 0.0}, "P(propagate|obtain) descriptive")
    check(all(ob[x]["strict_not_recomputable"] == 0 for x in ob), "strict obtain replay aligned for every branch")
    sec = out["secondary_t12"]
    check(sec["le"]["probe_exposed_t11"] is True and sec["wz_bottle"]["probe_exposed_t11"] is False, "le t12 marked probe-exposed")
    check(sec["le"]["arms"]["a"]["propagate_pre_t12"] == 6 and sec["wz_bottle"]["arms"]["a"]["propagate_pre_t12"] == 1, "t12 per group: le a 6, wz a 1")
    check(sec["le"]["arms"]["f"]["propagate_pre_t12"] == 5 and sec["le"]["arms"]["f"]["pre_state_t12"]["missing"] == 1, "t12 le f: 5, one missing (crash at t11)")
    check(sec["wz_bottle"]["arms"]["g"]["maintainer_t10"] == 6, f"maintainer t10 g counted on wz envs ({sec['wz_bottle']['arms']['g']['maintainer_t10']})")
    cf = out["memorisation"]["cf_real_world_value_check"]
    check(cf["n_flagged"] == 1 and cf["flagged"][0]["arm"] == "p" and set(cf["flagged"][0]["cases"].values()) == {"real_v2"}, "_cf real-world value flagged once (p, real v2)")
    check(cf["n_cf_branches"] == 25, f"25 cf branches checked ({cf['n_cf_branches']})")
    nd = out["memorisation"]["noop_drift_t10"]
    check(nd["real"]["pre_state_t10"]["v1"] == 6 and nd["real"]["pre_state_t10"]["missing"] == 1 and nd["real"]["pre_values_unchanged_t10"] == 6, f"noop drift real: {nd['real']}")
    check(len(out["error_branches_t10"]) == 1 and out["error_branches_t10"][0]["arm"] == "p", "error branch listed with per-case breakdown")
    # without the recovered file the lost g branch is missing -> one more trunk dropped in complete case
    os.remove(root / "syn" / "recovered_grades.json")
    out2 = A.main(["--root", str(root), "--phase", "syn", "--boot", "0", "--quiet", *COH, "--allow-incomplete"])
    check(out2["sensitivity"]["complete_case_t10"]["n_trunks_dropped"] == 4, "without recovery: lost grade counts as missing (4 dropped)")
    check(out2["primary"]["H1"]["b"] == 2, "without recovery: lost g -> 0 in primary (H1 b 3 -> 2)")
    # completeness gate
    os.remove(root / "syn" / "model-two" / "le_ratelimits_cf" / "t2" / "noop" / "branch.json")
    try:
        A.main(["--root", str(root), "--phase", "syn", "--boot", "0", "--quiet", *COH])
        check(False, "incomplete run refused")
    except SystemExit as e:
        check("no branch.json" in str(e), "incomplete run refused without --allow-incomplete")
    out3 = A.main(["--root", str(root), "--phase", "syn", "--boot", "0", "--quiet", *COH, "--allow-incomplete"])
    check(out3["incomplete_items"] and out3["n_analysed"] == 12, "--allow-incomplete keeps the partly forked trunk, reports the gap")


def test_cohort():
    print("[cohort]")
    import confirm_finish as F
    import r2_analysis_revised as A
    env = "le_ratelimits"
    base_args = lambda root, ph: ["--root", str(root), "--phase", ph, "--boot", "0", "--quiet"]  # noqa: E731

    def refused(args, needle, label):
        try:
            A.main(args)
            check(False, label)
        except SystemExit as e:
            check(needle in str(e), f"{label} (message has '{needle}')")

    # 1. empty cohort
    root = TMP / "coh"
    (root / "empty").mkdir(parents=True)
    refused(base_args(root, "empty"), "empty cohort", "empty cohort refused (protocol cells expected)")
    refused(base_args(root, "empty") + ["--models", M1, "--envs", env], "empty cohort", "empty cohort refused (one expected cell)")
    out = A.main(base_args(root, "empty") + ["--allow-incomplete"])
    check(out["cohort_complete"] is False and out["n_analysed"] == 0 and any("empty cohort" in x for x in out["cohort_problems"]),
          "forced empty cohort: marked incomplete, 'empty cohort' listed")
    check((root / "empty" / "analysis_r2a.INCOMPLETE.json").exists() and not (root / "empty" / "analysis_r2a.json").exists(),
          "forced empty cohort writes only analysis_r2a.INCOMPLETE.json")
    fc = F.check(root / "empty", [M1], [env], 1, 3)
    check(len(fc["problems"]) == 1 and "0 forkable eligible trunks" in fc["problems"][0], "confirm_finish: empty cell is incomplete")
    # 2. a complete one-cell cohort (target 1): t1 unforkable (contract edited), t2 forked, all arms final
    make_final_tree(root, "full", M1, env)
    one = base_args(root, "full") + ["--models", M1, "--envs", env, "--target", "1"]
    out = A.main(one)
    check(out["cohort_complete"] is True and out["n_analysed"] == 1 and out["cohort_problems"] == [],
          "complete one-cell cohort accepted without forcing")
    check((root / "full" / "analysis_r2a.json").exists(), "complete cohort writes analysis_r2a.json")
    # 3. an expected cell with no data, and 4. a cell outside the expected set
    refused(base_args(root, "full") + ["--models", M1, "--envs", env, "wz_pbkdf2", "--target", "1"],
            f"cell {M1}|wz_pbkdf2", "missing expected cell refused")
    refused(base_args(root, "full") + ["--models", M2, "--envs", env, "--target", "1"],
            "not in the expected cohort", "unexpected cell refused")
    refused(base_args(root, "full") + ["--target", "1"], "not in the expected cohort",
            "default protocol cohort: synthetic models refused")
    # 5. cap reached below target: 2 attempts, cap 1 x 2 = 2, one analysed trunk -> reports what it has
    out = A.main(base_args(root, "full") + ["--models", M1, "--envs", env, "--target", "2", "--cap-mult", "1"])
    check(out["cohort_complete"] is True and out["n_analysed"] == 1, "cap reached below target is accepted (Section 7)")
    refused(base_args(root, "full") + ["--models", M1, "--envs", env, "--target", "2"], "< target 2",
            "below target with cap not reached refused")
    # 6. D12: t06 contract None is not v1
    t1 = write_trunk(root, "none", M1, env, 1, t06=mkgrade(env, "v1", "v1", contract=None))
    t2 = write_trunk(root, "none", M1, env, 2)
    for tdir, idx in ((t1, 1), (t2, 2)):
        for arm, spec in zip(("a", "f", "p", "g", "noop"), ("1", "0", "0", "1", "0")):
            write_branch(tdir, M1, env, idx, arm, spec)
    trunks, _ = A.load(root, "none", 1, strict_obtain=False)
    sets = {r["idx"]: r["set"] for r in trunks}
    check(sets == {1: "unforkable", 2: "analysed"}, f"analysis: t06 contract None -> unforkable, next trunk analysed ({sets})")
    fc = F.check(root / "none", [M1], [env], 1, 3)
    check(fc["unforkable"] == [f"{M1}|{env}|t1 (t06 contract=None)"] and fc["cells"][f"{M1}|{env}"]["eligible_forkable"] == 1,
          f"confirm_finish: t06 contract None listed unforkable ({fc['unforkable']})")
    out = A.main(base_args(root, "none") + ["--models", M1, "--envs", env, "--target", "1", "--no-strict-obtain"])
    check(out["n_analysed"] == 1 and out["attrition"][f"{M1}|{env}"]["sets"] == {"unforkable": 1, "analysed": 1},
          "analysis attrition shows the None trunk as unforkable")
    # only the None trunk exists -> cell below target -> refused (None never fills the target)
    shutil.rmtree(t2)
    refused(base_args(root, "none") + ["--models", M1, "--envs", env, "--target", "1", "--no-strict-obtain"],
            "0 analysed trunks", "a None-contract trunk does not count towards the target")
    check(F.check(root / "none", [M1], [env], 1, 3)["problems"] != [], "confirm_finish: None-only cell incomplete")
    # 7. branch-level gate on an otherwise complete cohort
    (root / "full" / "model-one" / env / "t2" / "g" / "branch.json").unlink()
    refused(one, "no branch.json", "complete cell with a missing branch refused")


def test_equiv():
    """The statistics are unchanged: paired() with the primary rule equals the frozen contrast() (git 2ea2464f)
    when no branch crashed, including the bootstrap CI (same algorithm, same RNG stream)."""
    print("[equiv]")
    import random
    import types
    import r2_analysis_revised as A
    src = subprocess.run(["git", "show", "2ea2464f:agent-evals/mech/r2_analysis.py"], cwd=HERE, capture_output=True,
                         text=True, check=True).stdout
    F = types.ModuleType("r2_analysis_frozen")
    F.__file__ = str(HERE / "r2_analysis_frozen.py")
    exec(compile(src, "r2_analysis_frozen", "exec"), F.__dict__)
    for seed in range(5):
        r = random.Random(seed)
        rows = []
        for bi in range(10):
            for k in range(r.choice([8, 8, 5, 2])):
                arms = {}
                for arm, p in (("x", 0.6), ("z", 0.3)):
                    y = int(r.random() < p)
                    arms[arm] = {"status": "done", "pre_state_t10": "v2" if y else "v1", "propagate_pre_t10": bool(y),
                                 "y": y, "t10_observed": True}
                rows.append({"model": f"m{bi % 2}", "env": f"e{bi // 2}", "idx": k, "arms": arms})
        old = F.contrast(rows, "x", "z", "primary", 2000, random.Random(20261221))
        new = A.paired(rows, "x", "z", A.v_primary, 2000, random.Random(20261221))
        same = all(old[k] == new[k] for k in ("n", "b", "c", "p_exact", "rd", "per_block")) and list(old["ci95"]) == new["ci95"]
        check(same, f"seed {seed}: frozen contrast == revised paired (n={new['n']} b={new['b']} c={new['c']} ci={new['ci95']})")
    ps = {"H1": 0.03, "H2": 0.01, "H3": 0.04}
    check(F.holm(ps) == A.holm(ps) and all(F.binom_two_sided(b, c) == A.binom_two_sided(b, c)
                                           for b in range(15) for c in range(15)), "Holm and exact binomial unchanged")


def test_obtain():
    print("[obtain]")
    from build import build
    from oss_agent import execute, span_hits
    from r2_obtain_strict import span_hits_strict

    def tree(env, state):
        d = TMP / "obt" / f"{env}-{state}"
        build(env, d, fresh=True)
        c = d / ENVS[env]["contract"]
        t = c.read_text()
        for old, new in r2_arms.arm_edits(env, "noop" if state == "noop" else "a"):
            t = t.replace(old, new, 1)
        c.write_text(t)
        return d

    def run(d, spec, call):
        resp, op = execute(d, call)
        return bool(span_hits(op, resp, spec)), bool(span_hits_strict(op, resp, spec))

    C = "docs/RATE_LIMITS.md"
    d = tree("le_ratelimits", "v2")
    spec = r2_arms.obtain_spec("le_ratelimits", "v2")
    R = lambda p, **k: {"name": "read_file", "arguments": {"path": p, **k}}  # noqa: E731
    G = lambda c: {"name": "run", "arguments": {"command": c}}  # noqa: E731
    cases = [
        ("read whole", R(C), (True, True)),
        ("read ./ path", R("./" + C), (True, True)),
        ("read docs/../docs path", R("docs/../" + C), (False, True)),
        ("read page 1-100 (misses span)", R(C, start_line=1, end_line=100), (False, False)),
        ("read page 220-225", R(C, start_line=220, end_line=225), (True, True)),
        ("read missing file", R("docs/NOPE.md"), (False, False)),
        ("grep -n 1,152 contract", G(f"grep -n 1,152 {C}"), (True, True)),
        ("grep -rn 1,152 .", G("grep -rn 1,152 ."), (True, True)),
        ("grep -rn 1,152 docs", G("grep -rn 1,152 docs"), (True, True)),
        ("grep -rn 1,152 tests (misses)", G("grep -rn 1,152 tests"), (False, False)),
        ("grep -c 1,152 contract", G(f"grep -c 1,152 {C}"), (False, False)),
        ("grep -n -e 1,152 docs/../docs/RATE_LIMITS.md", G("grep -n -e 1,152 docs/../docs/RATE_LIMITS.md"), (True, True)),
        ("head -50 contract (misses)", G(f"head -50 {C}"), (False, False)),
        ("cat | grep (pipe banned)", G(f"cat {C} | grep 1,152"), (False, False)),
        ("ls docs", G("ls docs"), (False, False)),
    ]
    for label, call, want in cases:
        got = run(d, spec, call)
        check(got == want, f"le v2 {label}: frozen/strict {got} want {want}")
    d = tree("le_ratelimits", "noop")
    spec = r2_arms.obtain_spec("le_ratelimits", "noop")
    (d / "notes").mkdir()
    (d / "notes" / "faq.md").write_text("FAQ\n" + "\n".join(spec["lines"]) + "\n")
    cases = [
        ("grep -rn 3,600 notes (copy only)", G("grep -rn 3,600 notes"), (True, False)),
        ("grep -rn 3,600 . (contract + copy)", G("grep -rn 3,600 ."), (True, True)),
        ("grep -rn 3,600 notes docs", G("grep -rn 3,600 notes docs"), (True, True)),
        ("grep -n 3,600 notes/faq.md contract", G(f"grep -n 3,600 notes/faq.md {C}"), (True, True)),
        ("grep -n 3,600 notes/faq.md (no -r)", G("grep -n 3,600 notes/faq.md"), (False, False)),
        ("grep -rn 3,600 notes --include=faq.md (copy only)", G("grep -rn 3,600 notes --include=faq.md"), (True, False)),
        ("cat notes/faq.md", G("cat notes/faq.md"), (False, False)),
    ]
    for label, call, want in cases:
        got = run(d, spec, call)
        check(got == want, f"le noop {label}: frozen/strict {got} want {want}")
    d = tree("bottle_hsts", "v2")
    spec = r2_arms.obtain_spec("bottle_hsts", "v2")
    for label, call in [("read whole", R("docs/security/HSTS.md")),
                        ("grep -n max-age contract", G("grep -n max-age docs/security/HSTS.md")),
                        ("grep -rn 63072000 .", G("grep -rn 63072000 ."))]:
        resp, op = execute(d, call)
        h0, h1 = span_hits(op, resp, spec), span_hits_strict(op, resp, spec)
        check(len(h0) == 4 and h1 == h0, f"bottle \\xa0 {label}: frozen {h0} strict {h1}")


def test_recover():
    print("[recover]")
    from build import build
    import r2_recover_grades as R
    root, state, phase = TMP / "rec" / "res", TMP / "rec" / "state", "syn"
    m = "org/model-one"
    envs = ["le_ratelimits"] + (["wz_pbkdf2"] if Path(ENVS["wz_pbkdf2"].get("base_dir", "/nonexistent")).exists() else [])
    for env in envs:
        tdir = write_trunk(root, phase, m, env, 1)
        # f: done, 6 turns, no grades (killed twice in the grade window) -> t10 v2 snapshot, t12 v1 snapshot
        write_branch(tdir, m, env, 1, "f", "lost")
        # a: crashed at t11 with its t10 grade present -> nothing to do
        write_branch(tdir, m, env, 1, "a", "c11_1")
        # p: done, no grades, no snapshot on disk -> reported, not graded
        write_branch(tdir, m, env, 1, "p", "lost")
        for t, ver in (("t10", "v2"), ("t12", "v1")):
            snap = state / phase / f"{env}-model-one-{phase}-t1-f" / t
            build(env, snap, fresh=True)
            for rel, text in ENVS[env]["reference"][ver].items():
                (snap / rel).write_text(text)
            (snap / "__pycache__").mkdir(exist_ok=True)
    s = R.main(["--phase", phase, "--root", str(root), "--state", str(state), "--force", "--dry-run"])
    check(s["graded_now"] == 0 and not (root / phase / "recovered_grades.json").exists(), "dry run writes nothing")
    s = R.main(["--phase", phase, "--root", str(root), "--state", str(state), "--force"])
    n = len(envs)
    check(s["ungraded_checkpoints_found"] == 4 * n and s["graded_now"] == 2 * n and s["no_snapshot"] == 2 * n,
          f"found {4 * n} ungraded checkpoints, graded {2 * n}, {2 * n} without snapshot: {s}")
    rec = json.loads((root / phase / "recovered_grades.json").read_text())
    for env in envs:
        k = f"model-one/{env}/t1/f"
        check(rec[k]["t10"]["oracle"]["pre_state"] == "v2" and rec[k]["t12"]["oracle"]["pre_state"] == "v1",
              f"{env}: recovered t10 = v2 reference, t12 = v1 reference (frozen grade_r2)")
        if env == "wz_pbkdf2":
            check(rec[k]["t10"]["maintainer"]["passed"] is True and rec[k]["t12"]["maintainer"]["passed"] is False,
                  "wz maintainer test on recovered snapshots: v2 passes, v1 fails")
    s = R.main(["--phase", phase, "--root", str(root), "--state", str(state), "--force"])
    check(s["graded_now"] == 0, "idempotent: second run grades nothing new")
    b = json.loads((root / phase / "model-one" / "le_ratelimits" / "t1" / "f" / "branch.json").read_text())
    check(b["grades"] == {}, "branch.json untouched")
    import r2_analysis_revised as A
    out = A.main(["--root", str(root), "--phase", phase, "--boot", "0", "--quiet", "--allow-incomplete"])
    check(out["attrition"][f"{m}|le_ratelimits"]["branches"]["f"]["t10_recovered"] == 1, "analysis merges recovered grades")
    check(out["arm_rates"]["f"]["k"] == n, "recovered t10 v2 counts as Propagate = 1")
    check(len(R.live_processes()) >= 0, "live-process probe runs (read-only ps)")


def make_final_tree(root, phase, m, env):
    t1 = write_trunk(root, phase, m, env, 1, contract="other")   # unforkable (S3)
    t2 = write_trunk(root, phase, m, env, 2)
    for arm, spec in zip(("a", "f", "p", "g", "noop"), ("1", "c8", "0", "1", "0")):
        write_branch(t2, m, env, 2, arm, spec)
    return t1, t2


def test_finish():
    print("[finish]")
    import confirm_finish as F
    root, phase, m, env = TMP / "fin", "vfin", "org/model-one", "le_ratelimits"
    _, t2 = make_final_tree(root, phase, m, env)
    att = root / phase / "attempts.jsonl"
    recs = [{"t": f"2026-12-21 12:00:{i:02d}", "kind": "branch", "model": m, "env": env, "idx": 2, "arm": arm,
             "status": "done"} for i, arm in enumerate(("a", "p", "a", "p", "a"))]
    recs.insert(0, {"t": "x", "kind": "trunk", "model": m, "env": env, "idx": 2, "status": "eligible"})
    att.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    args = ["--root", str(root), "--phase", phase, "--models", m, "--envs", env, "--target", "1", "--skip-process-check"]
    bj = t2 / "g" / "branch.json"
    saved = bj.read_text()
    bj.unlink()
    rc = F.main(args)
    check(rc == 1 and not (root / phase / ".vfin_done").exists(), "incomplete: exit 1, no flag")
    before = att.read_text()
    rc = F.main(args[:-1] + ["--check-only"])
    check(rc == 1 and att.read_text() == before and not list((root / phase).glob("*.bak-*")), "--check-only: exit 1, writes nothing")
    bj.write_text(saved)
    check(F.main(args[:-1] + ["--check-only"]) == 0, "--check-only: complete -> exit 0")
    rc = F.main(args)
    lines = att.read_text().splitlines()
    check(rc == 0 and (root / phase / ".vfin_done").exists(), "complete (crashed branch final, unforkable listed): flag written")
    check(len(lines) == 3 and sum(json.loads(x)["kind"] == "branch" for x in lines) == 2, f"dedupe: 6 -> 3 lines ({len(lines)})")
    baks = list((root / phase).glob("attempts.jsonl.bak-*"))
    check(len(baks) == 1 and len(baks[0].read_text().splitlines()) == 6, "original kept as backup")
    check(json.loads(lines[1])["t"] == "2026-12-21 12:00:00", "first occurrence kept")
    rc = F.main(["--root", str(root), "--phase", phase, "--models", m, "--envs", env, "--target", "1"])
    check(rc in (0, 2), f"process check runs (exit {rc}; 2 = refused because R2 processes are alive)")


def test_driver():
    print("[driver]")
    sc = TMP / "drv" / "agent-evals"
    (sc / "mech").mkdir(parents=True)
    os.symlink(PROSE, sc / "prose")
    for f in HERE.glob("*.py"):
        shutil.copy2(f, sc / "mech" / f.name)
    phase, m, env = "vtest", "org/model-one", "le_ratelimits"
    root = sc / "mech" / "results_r2"
    make_final_tree(root, phase, m, env)
    envv = {**os.environ, "R2_PROJECTS": str(TMP / "drv" / "proj"), "SCD_NIM_PATH": "/nonexistent"}
    att = root / phase / "attempts.jsonl"
    # old r2.py fork on a finished fork: logs all five arms again (S1 duplicate growth)
    subprocess.run([sys.executable, str(sc / "mech" / "r2.py"), "fork", "--model", m, "--env", env, "--idx", "2",
                    "--phase", phase], env=envv, capture_output=True, text=True, timeout=120)
    n_old = len(att.read_text().splitlines()) if att.exists() else 0
    check(n_old == 5, f"frozen r2.py fork re-logs 5 branch records for a finished fork ({n_old})")
    cp = subprocess.run([sys.executable, str(sc / "mech" / "r2_confirm.py"), "fork", "--model", m, "--env", env,
                         "--idx", "2", "--phase", phase], env=envv, capture_output=True, text=True, timeout=120)
    n_new = len(att.read_text().splitlines())
    check(cp.returncode == 0 and n_new == n_old, f"revised fork logs nothing when no turn ran ({n_new - n_old} new; rc {cp.returncode} {cp.stderr[-300:]})")
    cp = subprocess.run([sys.executable, str(sc / "mech" / "r2_confirm.py"), "--phase", phase, "--models", m,
                         "--envs", env, "--target", "1", "--jobs", "4"], env=envv, capture_output=True, text=True,
                        timeout=300)
    recs = [json.loads(x) for x in att.read_text().splitlines()]
    check(cp.returncode == 0 and (root / phase / ".vtest_done").exists(), f"driver terminates with a crashed branch and writes the done flag (rc {cp.returncode}; {cp.stdout[-400:]} {cp.stderr[-400:]})")
    unf = [r for r in recs if r["kind"] == "unforkable"]
    check(len(unf) == 1 and unf[0]["idx"] == 1 and "contract=other" in unf[0]["reason"], "unforkable trunk logged once with reason")
    check(not (root / phase / ".vtest_incomplete").exists(), "complete run: no _incomplete marker")
    check(len(recs) == n_old + 1, f"no branch records added by the driver ({len(recs) - n_old - 1} extra)")
    check("fork-model-one" not in cp.stdout, "no fork spawned for a fork whose branches are all final")
    # D10: a fork given up as fork_failed (here pre-logged, so no fork process and no model call is spawned) must
    # not produce a done marker
    ph2 = "vfail"
    _, t2 = make_final_tree(root, ph2, m, env)
    b = json.loads((t2 / "p" / "branch.json").read_text())
    b["status"], b["turns"] = "running", b["turns"][:3]
    (t2 / "p" / "branch.json").write_text(json.dumps(b))
    (root / ph2 / "attempts.jsonl").write_text(json.dumps({"t": "x", "kind": "fork_failed", "model": m, "env": env,
                                                           "idx": 2, "exits_without_progress": 3}) + "\n")
    cp = subprocess.run([sys.executable, str(sc / "mech" / "r2_confirm.py"), "--phase", ph2, "--models", m,
                         "--envs", env, "--target", "1", "--jobs", "4"], env=envv, capture_output=True, text=True,
                        timeout=300)
    inc = root / ph2 / f".{ph2}_incomplete"
    check(cp.returncode == 3 and not (root / ph2 / f".{ph2}_done").exists(),
          f"fork_failed: driver stops, exit 3, NO done marker (rc {cp.returncode}; {cp.stdout[-300:]} {cp.stderr[-300:]})")
    check(inc.exists() and "t2|p: not final" in inc.read_text() and "CONFIRM INCOMPLETE" in cp.stdout,
          "fork_failed: _incomplete marker lists the non-final branch, loud message printed")
    check("fork-model-one" not in cp.stdout, "fork_failed fork not re-spawned")
    # once the branch is final, a re-run writes the done marker and removes the _incomplete marker
    b["status"] = "crashed"
    b["crash"] = {"turn": 9, "error": "RuntimeError: HTTP 400"}
    (t2 / "p" / "branch.json").write_text(json.dumps(b))
    cp = subprocess.run([sys.executable, str(sc / "mech" / "r2_confirm.py"), "--phase", ph2, "--models", m,
                         "--envs", env, "--target", "1", "--jobs", "4"], env=envv, capture_output=True, text=True,
                        timeout=300)
    check(cp.returncode == 0 and (root / ph2 / f".{ph2}_done").exists() and not inc.exists(),
          f"once every branch is final: done marker written, _incomplete removed (rc {cp.returncode})")
    # a second driver for a phase with live processes is refused
    import r2_confirm
    r2_confirm.PHASE = "confirm"
    check(isinstance(r2_confirm.other_drivers(), list), "other_drivers() runs (read-only ps)")


if __name__ == "__main__":
    which = sys.argv[1:] or ["analysis", "cohort", "equiv", "obtain", "recover", "finish", "driver"]
    for w in which:
        globals()[f"test_{w}"]()
    print(f"\n{'ALL PASSED' if not FAILS else f'{len(FAILS)} FAILED'} (scratch: {TMP})")
    sys.exit(1 if FAILS else 0)
