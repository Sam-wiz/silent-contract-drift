#!/bin/bash
# Re-run an agy batch until complete, waiting for the quota window between passes.
#   ./run_agy_retry.sh cued agyopus claude-opus-5-5-medium 2
cd "$(dirname "$0")"
for pass in 1 2 3 4 5; do
  ./run_agy.sh "$@"
  left=$(grep -l "failed; stopping" results/*-"$2"*.log 2>/dev/null | wc -l | tr -d ' ')
  echo "pass $pass: $left incomplete"; [ "$left" = 0 ] && exit 0
  agy usage 2>&1 | grep -i "five hour"
  sleep 3600
done
