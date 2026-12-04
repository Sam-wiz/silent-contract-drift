#!/bin/bash
# Antigravity CLI (Google) replication: control (a) vs guard notice in the prompt (g), 3 reps.
#   ./run_agy.sh full  TAG MODEL [P]   # billing, orders, shipping + their *_ind variants + bottle_limits
#   ./run_agy.sh cued  TAG MODEL [P]   # billing, orders, shipping + bottle_limits
# Models carry their effort in the id, e.g. gemini-4-neon-medium. Resume-safe.
cd "$(dirname "$0")"
set_=$1; tag=$2; model=$3; P=${4:-3}
envs="billing orders shipping bottle_limits"
[ "$set_" = full ] && envs="$envs billing_ind orders_ind shipping_ind"
mkdir -p results
for rep in 1 2 3; do for env in $envs; do for arm in a g; do
  echo "$env $arm $rep $model $tag"
done; done; done | xargs -P "$P" -L 1 sh -c '
  run="$0-$1-$4"; [ "$2" -gt 1 ] && run="$run-r$2"
  python3 -c "import json,sys; g=json.load(open(\"results/$run.grade.json\")); sys.exit(0 if g[\"transcript\"].get(\"turns\")==12 else 1)" 2>/dev/null && exit 0
  python3 drive.py "$0" "$1" --rep "$2" --tag "$4" --model "$3" --client agy > "results/$run.log" 2>&1
  grep -q "failed; stopping" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1'
