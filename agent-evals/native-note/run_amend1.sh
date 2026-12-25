#!/bin/bash
# AMENDMENT_01 launcher. Usage: ./run_amend1.sh probe|B|topup   (at most 2 sessions in parallel, schedule order)
cd "$(dirname "$0")"
python3 - "$1" <<'PY' | xargs -P 2 -L 1 bash -c 'python3 drive_amend1.py "$@" >> logs/amend1-$0.log 2>&1' STAGE
import json, sys
for x in json.load(open("SCHEDULE_A1.json"))[sys.argv[1]]:
    print(" ".join(map(str, x)))
PY
echo "AMEND1_${1}_DONE" >> logs/amend1-STAGE.log
