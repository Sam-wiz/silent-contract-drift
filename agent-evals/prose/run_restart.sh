#!/bin/bash
# Does Antigravity's per-turn "server restart ... check on status" notice cause re-reads?
# Arm r adds that notice to turns 2-12 under Claude Code. 7 envs x 3 reps. Resume-safe.
#   ./run_restart.sh TAG MODEL [P]      e.g. ./run_restart.sh sonnet sonnet 4
cd "$(dirname "$0")"
tag=$1; model=$2; P=${3:-4}
mkdir -p results
for rep in 1 2 3; do for env in billing billing_ind shipping shipping_ind orders orders_ind bottle_limits; do
  echo "$env r $rep $model $tag"
done; done | xargs -P "$P" -L 1 sh -c '
  run="$0-$1-$4"; [ "$2" -gt 1 ] && run="$run-r$2"
  python3 -c "import json,sys; g=json.load(open(\"results/$run.grade.json\")); sys.exit(0 if g[\"transcript\"].get(\"turns\")==12 else 1)" 2>/dev/null && exit 0
  python3 drive.py "$0" "$1" --rep "$2" --tag "$4" --model "$3" --client claude > "results/$run.log" 2>&1
  grep -q "failed; stopping" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1'
