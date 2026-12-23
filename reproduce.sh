#!/usr/bin/env bash
# Rebuild the paper's session tables from the saved grades and transcripts.
# No model or API calls; standard-library Python 3.11+; about 20 seconds.
set -euo pipefail
cd "$(dirname "$0")/agent-evals/prose"
python3 clean_analysis.py          # main tables, Fisher tests -> results/clean_rows.json
python3 timely.py     > /dev/null  # timely vs late repair      -> results/timely.json
python3 cluster_stats.py > /dev/null  # trunk-clustered CIs     -> results/cluster_stats.json
python3 analysis_agy.py  > /dev/null  # Antigravity + harness   -> results/summary_agy.json
python3 analysis6.py     > /dev/null  # forked-session contrasts -> results6/summary.json
if git diff --quiet -- results results6 2>/dev/null; then
  echo "OK: rebuilt results match the committed files exactly."
else
  echo "Rebuilt results differ from the committed files:"; git diff --stat -- results results6; exit 1
fi

# Training study (Appendix): recompute the preregistered decision and the ownership follow-up from released rows.
cd ../finetune/selective
SCD_RELEASED=1 python3 criteria.py > /dev/null
python3 release_ownership.py check
