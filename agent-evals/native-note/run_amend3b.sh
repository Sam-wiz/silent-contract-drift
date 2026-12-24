#!/bin/bash
# AMENDMENT_03b launcher: the frozen C3-Y order with the four Z55i anchors interleaved.
# Usage: ./run_amend3b.sh YZ   (at most 2 sessions in parallel, schedule order, no retries)
cd "$(dirname "$0")"
mkdir -p logs
python3 - "$1" <<'PY' | xargs -P 2 -L 1 bash -c 'if [ "$2" = Z55i ]; then python3 drive_amend3b.py "$@"; else python3 drive_amend3.py "$@"; fi >> logs/amend3b.log 2>&1' STAGE
import json, sys
for x in json.load(open("SCHEDULE_A3b.json"))[sys.argv[1]]:
    print(" ".join(map(str, x)))
PY
echo "AMEND3B_${1}_DONE" >> logs/amend3b.log
