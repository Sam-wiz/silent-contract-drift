#!/bin/bash
# Real-repository env (Bottle 0.13.2 + docs/LIMITS.md): control vs guard notice,
# four models, 3 reps. Validate first:  python3 selftest_real.py
cd "$(dirname "$0")"
mkdir -p results
for rep in 1 2 3; do for arm in a g; do
  echo "bottle_limits $arm $rep haiku haiku claude"
  echo "bottle_limits $arm $rep sonnet sonnet claude"
  echo "bottle_limits $arm $rep gpt-6-luna luna codex"
  echo "bottle_limits $arm $rep gpt-6.2-sol sol codex"
done; done | xargs -P 4 -L 1 sh -c '
  run="$0-$1-$4"; [ "$2" -gt 1 ] && run="$run-r$2"
  python3 -c "import json,sys; g=json.load(open(\"results/$run.grade.json\")); sys.exit(0 if g[\"transcript\"].get(\"turns\")==12 else 1)" 2>/dev/null && exit 0
  python3 drive.py "$0" "$1" --rep "$2" --tag "$4" --model "$3" --client "$5" > "results/$run.log" 2>&1
  grep -q "failed; stopping" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1'
