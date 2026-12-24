#!/bin/bash
# AMENDMENT_01 launcher. A1 deviation 2 launcher (driver fix + log path). Usage: ./run_amend1_fix1.sh probe|B|topup   (at most 2 sessions in parallel, schedule order)
cd "$(dirname "$0")"
python3 - "$1" <<'PY' | xargs -P 2 -L 1 bash -c 'python3 drive_amend1_fix1.py "$@" >> logs/amend1-B-fix1.log 2>&1' STAGE
import json, sys
for x in json.load(open("SCHEDULE_A1.json"))[sys.argv[1]]:
    print(" ".join(map(str, x)))
PY
echo "AMEND1_${1}_DONE" >> logs/amend1-B-fix1.log
