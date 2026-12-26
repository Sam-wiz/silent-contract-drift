"""Recount paper numbers that no tracked result file states in the form the paper prints.

    python3 -E -s paper/tools/trace_recounts.py

Writes paper/tools/TRACE_RECOUNTS.json, which NUMBER_SOURCES.txt lists as a source for
check_numbers_v2.py. Companion to appendix_recounts.py (kept unchanged): every value here is
recomputed from git-tracked inputs, nothing is copied from the paper, and no agent-written code runs.
Side effects: criteria.py rewrites its git-ignored results/criteria.json (as in appendix_recounts.py);
native-note/retro.py runs with its output redirected to a temporary folder, so the tracked
results/retro.json (the authors' archive count) is not touched.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
AE = ROOT / "agent-evals"
out = {}


def tex_p(p):
    """A p-value in the paper's one-significant-digit TeX form, e.g. 3.33e-16 -> 3\\times10^{-16}."""
    mant, exp = f"{p:.0e}".split("e")
    return f"{mant}\\times10^{{{int(exp)}}}"


# 1. R2-A H2 Holm-adjusted p (analysis of record).
r2a = json.loads((AE / "mech/results_r2_confirm/analysis_r2a.json").read_text())
out["r2a_H2_holm_p_tex"] = tex_p(r2a["primary"]["H2"]["p_holm"])

# 2. Sign-off replies (prose/analysis7.py load(), pilot trunk excluded): stale-unaware replies with a
#    recorded read by client, stale sources, and the fresh-review groups.
sys.path.insert(0, str(AE / "prose"))
import analysis7  # noqa: E402  read-only

rows, reviews = analysis7.load()
su = [r for r in rows if r["group"] == "stale-unaware"]
out["signoff_stale_unaware_replies_with_read"] = {
    "claude_code": sum(r["read"] for r in su if r.get("client") == "claude"),
    "codex": sum(r["read"] for r in su if r.get("client") == "codex")}
stale_src = {r["src"] for r in rows if r["group"] in ("stale-unaware", "stale-aware")}
out["signoff_stale_sources"] = len(stale_src)
groups = {}
for v in reviews:
    groups[v["group"]] = groups.get(v["group"], 0) + 1
out["fresh_review_sessions_by_group"] = groups  # fresh = repaired, noop = benign change

# 3. Judge input lengths: the slice each judge script applies to the reply or report text.
j7 = (AE / "prose/judge7.py").read_text()
jr = (AE / "prose/judge_reports.py").read_text()
out["judge_chars"] = {
    "signoff_reply": int(re.search(r"\['reply'\]\[-(\d+):\]\}\"", j7).group(1)),
    "fresh_review": int(re.search(r"REVIEW:\\n\{it\['reply'\]\[-(\d+):\]", j7).group(1)),
    "final_report": int(re.search(r"REPORT:\\n\{it\['report'\]\[-(\d+):\]", jr).group(1))}

# 4. Claude Code's built-in change note on the released transcripts (native-note/retro.py, output
#    redirected; the tracked retro.json keeps the archive count).
sys.path.insert(0, str(AE / "native-note"))
import retro  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    (pathlib.Path(tmp) / "results").mkdir()
    retro.HERE = pathlib.Path(tmp)
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        retro.main()
    rr = json.loads((pathlib.Path(tmp) / "results" / "retro.json").read_text())
cross = sum(rr["cross_turn_by_last_touch"].values())
out["builtin_note_released"] = {"sessions": rr["sessions"], "sessions_with_note": rr["sessions_with_note"],
                                "notes": cross + rr["same_turn"] + rr["no_prior_touch"], "cross_turn": cross}

# 5. Ownership study (released/ownership.json): Newcombe intervals in percentage points, run count.
own = json.loads((AE / "finetune/selective/released/ownership.json").read_text())


def pp(ci):
    return [round(100 * x, 1) for x in ci]


out["ownership_ci95_pp"] = {"primary_own_vs_attr": pp(own["primary_own_vs_attr_timely"]["ci95"]),
                            "own_vs_none": pp(own["secondary"]["own_vs_none_timely"]["ci95"]),
                            "attr_vs_none": pp(own["secondary"]["attr_vs_none_timely"]["ci95"])}
out["ownership_main_runs_completed"] = sum(own["complete"].values())

# 6. ink-select-1: S2 interval (criteria.py on the released rows, as in appendix_recounts.py) and
#    distinct training tokens (each training example counted once: epoch-0 steps of the run logs).
SEL = AE / "finetune/selective"
subprocess.run([sys.executable, "-I", "criteria.py"], cwd=SEL, env=dict(os.environ, SCD_RELEASED="1"),
               check=True, capture_output=True)
crit = json.loads((SEL / "results/criteria.json").read_text())
out["ink_select_timely_select_minus_always_ci95_pp"] = [round(100 * x) for x in crit["ci95"]["timely select-always"]]
tok = {}
for run in ("select-s0", "select-s1", "always-s0", "always-s1"):
    steps = [json.loads(line) for line in (SEL / "released" / f"{run}.train.jsonl").read_text().splitlines()]
    e0 = [s["fb"]["total_tokens:sum"] for s in steps if s["epoch"] == 0]
    tok[run] = {"steps": len(steps), "distinct_tokens_M": round(sum(e0) / 1e6, 2)}
    if run.startswith("select"):
        n0 = next(i for i, s in enumerate(steps) if s["epoch"] == 1)  # first pass of the initial dataset
        tok[run]["initial_dataset_tokens_M"] = round(sum(s["fb"]["total_tokens:sum"] for s in steps[:n0]) / 1e6, 2)
out["ink_select_training_tokens"] = tok

(ROOT / "paper/tools/TRACE_RECOUNTS.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
