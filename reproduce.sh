#!/usr/bin/env bash
# Rebuild the paper's session tables from the saved grades and transcripts.
# No model or API calls; standard-library Python 3.11+; about 20 seconds. Run from a git checkout.
#
# What is checked, and how:
#   byte for byte:  results/clean_rows.json, results/cluster_stats.json, results/summary_agy.json,
#                   results6/summary.json
#   same records:   results/timely.json (row order follows the file system) and the "harness" block of
#                   results/timely_other.json
#   not rebuildable from the release: the "real" block of results/timely_other.json (real-edit timing).
#                   Its client and edit-turn fields come from tool-call exports (transcripts/<run>/tNN.jsonl)
#                   that are not released, so a rebuild loses them. The committed timing files are restored
#                   after the comparison.
set -euo pipefail
cd "$(dirname "$0")/agent-evals/prose"
OUT="results/clean_rows.json results/cluster_stats.json results/summary_agy.json results6/summary.json results/timely.json results/timely_other.json"
if ! git diff --quiet HEAD -- $OUT; then
  echo "Refusing to run: these output files have uncommitted changes, which the rebuild would overwrite:"
  git diff --stat HEAD -- $OUT; exit 2
fi
python3 clean_analysis.py          # main tables, Fisher tests -> results/clean_rows.json
python3 timely.py     > /dev/null  # timely vs late repair      -> results/timely.json, results/timely_other.json
python3 cluster_stats.py > /dev/null  # trunk-clustered CIs     -> results/cluster_stats.json
python3 analysis_agy.py  > /dev/null  # Antigravity + harness   -> results/summary_agy.json
python3 analysis6.py     > /dev/null  # forked-session contrasts -> results6/summary.json

status=0
BYTE="results/clean_rows.json results/cluster_stats.json results/summary_agy.json results6/summary.json"
if git diff --quiet HEAD -- $BYTE; then
  echo "OK: clean rows, cluster statistics, Antigravity and forked-session summaries match the committed files byte for byte."
else
  echo "Rebuilt results differ from the committed files:"; git diff --stat HEAD -- $BYTE; status=1
fi

python3 - <<'PY' || status=1
import json, subprocess, sys

def committed(path):
    return json.loads(subprocess.check_output(["git", "show", "HEAD:./" + path]))

def same_records(a, b):
    key = lambda r: json.dumps(r, sort_keys=True)
    return sorted(map(key, a)) == sorted(map(key, b))

ok = True
new, old = json.load(open("results/timely.json")), committed("results/timely.json")
if same_records(new, old):
    print(f"OK: results/timely.json has the same {len(new)} records as the committed file.")
else:
    print("results/timely.json differs from the committed file in content."); ok = False
new, old = json.load(open("results/timely_other.json")), committed("results/timely_other.json")
if same_records(new["harness"], old["harness"]):
    print(f"OK: results/timely_other.json harness block has the same {len(new['harness'])} records.")
else:
    print("results/timely_other.json harness block differs from the committed file."); ok = False
lost = sum(a != b for a, b in zip(sorted(new["real"], key=lambda r: r["run"]), sorted(old["real"], key=lambda r: r["run"])))
print(f"SKIP: real-edit timing block ({len(old['real'])} rows; {lost} lose fields without the unreleased tool-call exports).")
sys.exit(0 if ok else 1)
PY
git checkout HEAD -- results/timely.json results/timely_other.json
[ "$status" -eq 0 ] || exit 1

# Training study (Appendix): recompute the preregistered decision and the ownership follow-up from released rows.
cd ../finetune/selective
SCD_RELEASED=1 python3 criteria.py > /dev/null
python3 release_ownership.py check
