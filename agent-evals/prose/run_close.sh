#!/bin/bash
# Closing batch: arms a, b, c x 3 envs x 3 reps on one model, 4 sessions at a time.
#   ./run_close.sh [model] [tag] [client]   default: swe-2-flash-medium (free), tag "flash", client devin
#   ./run_close.sh haiku haiku claude      cross-vendor replication on Claude Code (paid)
# Runs whose first turn fails are not graded, so they can't skew the summary.
cd "$(dirname "$0")"
MODEL="${1:-swe-2-flash-medium}"
TAG="${2:-flash}"
CLIENT="${3:-devin}"
mkdir -p results
ARMS="${ARMS:-a b c}"
for rep in 1 2 3; do for arm in $ARMS; do for env in ${ENVS_LIST:-billing orders shipping}; do
  echo "$env $arm $rep"
done; done; done | xargs -P 4 -L 1 sh -c '
  run="$0-$1-'"$TAG"'"; [ "$2" -gt 1 ] && run="$run-r$2"
  python3 -c "import json,sys; g=json.load(open(\"results/$run.grade.json\")); sys.exit(0 if g[\"transcript\"].get(\"turns\")==12 else 1)" 2>/dev/null && exit 0
  python3 drive.py "$0" "$1" --rep "$2" --tag '"$TAG"' --model '"$MODEL"' --client '"$CLIENT"' > "results/$run.log" 2>&1
  grep -q "first turn failed" "results/$run.log" || python3 grade.py "$run" > /dev/null 2>&1'
[ -n "$NO_SUMMARY" ] || python3 summary.py | tee results/SUMMARY.md
