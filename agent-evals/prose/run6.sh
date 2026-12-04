#!/bin/bash
# Phase 6 (2026-12-02): 14 fork conditions x 3 envs x 4 trunks per model.
#   ./run6.sh haiku 4      # model, parallel trunks
# Resume-safe: drive6.py skips forks that already have a complete grade.
cd "$(dirname "$0")"
MODEL="$1"; P="${2:-4}"; TRUNKS="${TRUNKS:-1 2 3 4}"
mkdir -p results6
for k in $TRUNKS; do for env in billing shipping retention; do echo "$env $k"; done; done |
  xargs -P "$P" -L 1 sh -c 'python3 drive6.py "$0" '"$MODEL"' "$1" >> "results6/p6-$0-'"$MODEL"'-t$1.log" 2>&1'
