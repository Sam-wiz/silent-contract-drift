#!/bin/bash
# Phase 5: 3 envs x 2 arms, 12 turns each, 3 sessions at a time.
#   ./run_all.sh [model]        default model: swe-2-medium
cd "$(dirname "$0")"
MODEL="${1:-swe-2-medium}"
mkdir -p results
for arm in a c; do
  for env in billing orders shipping; do
    python3 drive.py "$env" "$arm" --model "$MODEL" > "results/$env-$arm.log" 2>&1 &
  done
  wait
done
for arm in a c; do for env in billing orders shipping; do python3 grade.py "$env" "$arm" > /dev/null; done; done
python3 summary.py | tee results/SUMMARY.md
