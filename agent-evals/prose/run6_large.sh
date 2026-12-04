#!/bin/bash
# Phase 6 on the larger model per vendor: a subset of conditions, prose + markdown envs, 2 trunks.
#   ./run6_large.sh sonnet 2     # model, parallel trunks
cd "$(dirname "$0")"
MODEL="$1"; P="${2:-2}"
CONDS="a,g,noop_g,noop_span,noisy_g,cry_g,wrong_g,late_g,early_a,revert_g,compact_a,compact_g"
for k in 1 2; do for env in billing shipping; do echo "$env $k"; done; done |
  xargs -P "$P" -L 1 sh -c 'python3 drive6.py "$0" '"$MODEL"' "$1" --conds '"$CONDS"' >> "results6/p6-$0-'"$MODEL"'-t$1.log" 2>&1'
