#!/bin/bash
cd "$(dirname "$0")"
for run in "ledger la" "ledger lc" "flags la"; do python3 drive_long.py $run > results/$(echo $run | tr ' ' '-').log 2>&1 & done
wait
for run in "flags lc" "inventory la" "inventory lc"; do python3 drive_long.py $run > results/$(echo $run | tr ' ' '-').log 2>&1 & done
wait
