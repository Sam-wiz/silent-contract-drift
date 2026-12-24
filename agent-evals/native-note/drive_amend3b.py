"""AMENDMENT_03b driver: the claude-sonnet-5-5 anchor on the private C3-Y environments.

Reuses the frozen drive_amend3 unchanged. Swaps only the pinned model id (claude-sonnet-5-6 -> claude-sonnet-5-5)
and adds one cell, Z55i = invisible git change (same as Yi). Run names: {env}-a-c3Z55i-r{rep}.
Usage: python3 drive_amend3b.py payouts|lockout Z55i REP
"""
import sys

import drive_amend3 as a3

ANCHOR_MODEL = "claude-sonnet-5-5"
assert a3.d.FLAGS[1] == a3.MODEL_ID == "claude-sonnet-5-6"
a3.MODEL_ID = a3.d.FLAGS[1] = a3.d.MODEL = ANCHOR_MODEL
a3.CELLS["Z55i"] = a3.CELLS["Yi"]

if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("payouts", "lockout") or sys.argv[2] != "Z55i":
        raise SystemExit(__doc__)
    a3.main()
