import hashlib, json, subprocess, sys, datetime as dt
from pathlib import Path
C7 = Path(sys.argv[1]); V2 = C7.parent / "pr1v2" / "agent-evals"
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
own = ["C7_PROTOCOL.md", "c7_domains.py", "c7_envs.py", "c7_drive.py", "c7_power.py", "results/c7_power.json", "C7_LEAK_AUDIT.json", "c7_prompt_audit.json",
       "results/c7_selftest.log", "results/c7_scorer_preflight.json", "results/c7_dry_run.json",
       "results/c7_resume_test.json", "results/c7_plan.tsv"]
deps = ["drift-v2/c4_envs.py", "drift-v2/c4_drive.py", "drift-v2/c4_score.py", "drift-v2/c4_xmodel.py",
        "drift-v2/c4x_codex_events.py", "drift-v2/c4_analyze.py", "drift-v2/c5_envs.py", "drift-v2/c6_envs.py",
        "drift-v2/c6_drive.py", "prose/envs.py", "prose/grade.py"]
missing = [d for d in deps if not (V2 / d).exists()]
assert not missing, missing
repo = V2.parent
dirty = subprocess.run(["git", "-C", str(repo), "status", "--porcelain", "--"] + [f"agent-evals/{d}" for d in deps],
                       capture_output=True, text=True).stdout.strip()
assert not dirty, dirty
# r3 fix 8: regenerated outputs must match the frozen copies byte for byte
import tempfile
run = lambda *c: subprocess.run([sys.executable, "-E", "-s", *c], cwd=C7, capture_output=True, text=True, check=True).stdout
assert run("c7_drive.py", "plan") == (C7 / "results/c7_plan.tsv").read_text(), "stale c7_plan.tsv"
assert run("c7_drive.py", "selftest") == (C7 / "results/c7_selftest.log").read_text(), "stale c7_selftest.log"
with tempfile.TemporaryDirectory() as td:
    run("-c", f"import pathlib, c7_envs; c7_envs.render_audit(pathlib.Path({str(Path(td) / 'a.json')!r}))")
    assert (Path(td) / "a.json").read_bytes() == (C7 / "c7_prompt_audit.json").read_bytes(), "stale c7_prompt_audit.json"
J = lambda f: json.loads((C7 / f).read_text())
dr, pf, rt, la = J("results/c7_dry_run.json"), J("results/c7_scorer_preflight.json"), J("results/c7_resume_test.json"), J("C7_LEAK_AUDIT.json")
assert dr["all_pass"] and pf["all_pass"] and rt["all_pass"] and la["pass"]
out = {"study": "C7", "frozen_at": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds"),
       "files": {f: h(C7 / f) for f in own},
       "deps_repo_head": subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
       "deps": {d: h(V2 / d) for d in deps},
       "checks": {"selftest": "pass", "preflight_cells": pf["n_cells"], "dry_run_checks": len(dr["checks"]),
                  "resume_trials": len(rt["trials"]), "leak_audit": "pass", "regenerated_outputs_match": True},
       "model_calls_before_freeze": 0}
(C7 / "C7_FREEZE.json").write_text(json.dumps(out, indent=1) + "\n")
print(h(C7 / "C7_FREEZE.json"), out["deps_repo_head"][:8])
