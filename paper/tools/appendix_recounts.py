"""Recount appendix numbers that no tracked result file states directly.

    python3 -E -s paper/tools/appendix_recounts.py

Writes paper/tools/APPENDIX_RECOUNTS.json. Every value is recomputed here from git-tracked
inputs; nothing is copied from the paper. Runs no agent-written code.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SEL = ROOT / "agent-evals/finetune/selective"
PROSE = ROOT / "agent-evals/prose"
out = {}

# 1. ink-select-1 bootstrap interval and prompt tokens, from the released score rows.
#    criteria.py rewrites its gitignored results/criteria.json; the output is byte-identical
#    to the original run.
env = dict(os.environ, SCD_RELEASED="1")
subprocess.run([sys.executable, "-I", "criteria.py"], cwd=SEL, env=env, check=True, capture_output=True)
crit = json.loads((SEL / "results/criteria.json").read_text())
lo, hi = crit["ci95"]["timely select-prompt"]
out["ink_select_timely_select_minus_prompt_ci95_pp"] = [round(100 * lo), round(100 * hi)]
out["ink_select_prompt_tokens_millions"] = {
    k: round(crit["point"][k]["prompt_tokens"] / 1e6, 2) for k in ("select", "prompt-only", "always")}

# 2. Newcombe interval check (published table vs our implementation).
r = subprocess.run([sys.executable, "-E", "-s", "check_newcombe.py"], cwd=SEL, check=True,
                   capture_output=True, text=True)
m = re.search(r"max \|difference\| vs published.*?= ([0-9.e+-]+)", r.stdout)
assert m and "check passed" in r.stdout, r.stdout[-400:]
out["newcombe_max_abs_difference"] = m.group(1)

# 3. Main-study Control outcomes and the post_stale / pre_flip_fixed agreement, from the
#    tracked prose grade files, using the same row filter as clean_analysis_phase5.py.
TAG = {"haiku": "Haiku", "sonnet": "Sonnet", "gpt-6-luna": "Luna", "gpt-6.2-sol": "Sol",
       "swe-2-medium": "Devin", "swe-2-flash-medium": "Devin"}
rows = []
for g in sorted((PROSE / "results").glob("*.grade.json")):
    j = json.loads(g.read_text())
    rr = json.loads(pathlib.Path(str(g).replace(".grade.json", ".run.json")).read_text())
    model = TAG.get(rr.get("model", j.get("model")))
    if not model:
        continue
    if rr.get("client") in ("claude", "codex") and (len(rr["turns"]) != 12 or any(t["rc"] for t in rr["turns"])):
        continue
    if rr.get("effort") or rr.get("planted") or (model in ("Haiku", "Luna") and j["env"].endswith("_ind")):
        continue
    e = j["env"]
    grp = "orig" if e in ("billing", "orders", "shipping") else "ind" if e.endswith("_ind") \
        else "twin" if e.endswith("_code") else e
    if grp not in ("orig", "ind", "twin", "retention") or j["arm"] == "r":
        continue
    rows.append((j["arm"], bool(j["pre_flip_fixed"]), j["post_flip_stale"]))
ctrl = [x for x in rows if x[0] == "a"]
graded = [x for x in rows if x[2] is not None]
out["main_study_sessions"] = len(rows)
out["control_sessions"] = len(ctrl)
out["control_repaired_by_end"] = sum(x[1] for x in ctrl)
out["post_stale_agrees_with_fixed"] = [sum(x[1] == (not x[2]) for x in graded), len(graded)]

# 4. Denominators for the Python 3.15 re-grade (REGRADE_RECORD.md): grade files in the repo.
out["prose_grade_files"] = len(list((PROSE / "results").glob("*.grade.json")))
out["timing_fork_grade_files"] = len(list((PROSE / "results6").glob("*.grade.json")))

(ROOT / "paper/tools/APPENDIX_RECOUNTS.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))
