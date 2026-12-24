#!/bin/bash
# AMENDMENT_03 launcher. Usage: ./run_amend3.sh Y   (at most 2 sessions in parallel, schedule order)
cd "$(dirname "$0")"
mkdir -p logs
python3 - "$1" <<'PY' | xargs -P 2 -L 1 bash -c 'python3 drive_amend3.py "$@" >> logs/amend3.log 2>&1' STAGE
import json, sys
for x in json.load(open("SCHEDULE_A3.json"))[sys.argv[1]]:
    print(" ".join(map(str, x)))
PY
echo "AMEND3_${1}_DONE" >> logs/amend3.log
