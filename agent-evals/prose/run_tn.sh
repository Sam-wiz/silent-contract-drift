#!/bin/bash
# Timing x naming forks (drive_tn.py): 3 upstream-edit envs x Haiku/Luna x 2 trunks, 5 branches each (60).
cd "$(dirname "$0")"
mkdir -p results_tn
for k in 1 2; do for env in owasp_pbkdf2 owasp_argon2 le_ratelimits; do for m in haiku luna; do
  echo "$env $m $k"
done; done; done | xargs -P ${TN_PAR:-3} -L 1 sh -c 'python3 drive_tn.py "$0" "$1" "$2" > "results_tn/$0-$1-t$2.log" 2>&1'
