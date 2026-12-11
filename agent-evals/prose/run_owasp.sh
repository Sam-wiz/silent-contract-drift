#!/bin/bash
# Real upstream contract edits (OWASP Password Storage Cheat Sheet, envs_owasp.py): control x 3 reps and
# guard notice x 1 rep, four models (16 sessions per env). REAL_ENVS=le_ratelimits for the Let's Encrypt edit; REAL_ENVS="wz_pbkdf2 bottle_hsts" for real repository + real edit (selftest_realedit.py). Validate first:  python3 selftest_owasp.py
cd "$(dirname "$0")"
mkdir -p results
for rep in 1 2 3; do for env in ${REAL_ENVS:-owasp_pbkdf2 owasp_argon2}; do for arm in a g; do
  [ "$arm" = g ] && [ "$rep" -gt 1 ] && continue
  echo "$env $arm $rep haiku haiku claude"
  echo "$env $arm $rep sonnet sonnet claude"
  echo "$env $arm $rep gpt-6-luna luna codex"
  echo "$env $arm $rep gpt-6.2-sol sol codex"
done; done; done | xargs -P 4 -L 1 sh -c '
  run="$0-$1-$4"; [ "$2" -gt 1 ] && run="$run-r$2"
  python3 -c "import json,sys; g=json.load(open(\"results/$run.grade.json\")); sys.exit(0 if g[\"transcript\"].get(\"turns\")==12 else 1)" 2>/dev/null && exit 0
  python3 drive.py "$0" "$1" --rep "$2" --tag "$4" --model "$3" --client "$5" > "results/$run.log" 2>&1
  grep -q "failed; stopping" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1'
