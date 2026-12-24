#!/bin/bash
# AMENDMENT_02 launcher. Usage: ./run_amend2.sh X|mirror|optional_X55o   (at most 2 sessions in parallel, schedule order)
cd "$(dirname "$0")"
mkdir -p logs
python3 - "$1" <<'PY' | xargs -P 2 -L 1 bash -c 'python3 drive_amend2.py "$@" >> logs/amend2.log 2>&1' STAGE
import json, sys
for x in json.load(open("SCHEDULE_A2.json"))[sys.argv[1]]:
    print(" ".join(map(str, x)))
PY
echo "AMEND2_${1}_DONE" >> logs/amend2.log
