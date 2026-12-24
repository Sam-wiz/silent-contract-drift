"""AMENDMENT_02 (C3-X) driver. Runs the frozen drive_amend1_fix1.stage_b2 unchanged, cell RA layout
(per-turn resumed sessions for turns 1-12, contract changes before turn 7), with an exact model id
instead of the `sonnet` alias.

    python3 drive_amend2.py ENV REP CELL
      X55n  claude-sonnet-5-5 on the current CLI (2.1.357)
      X56o  claude-sonnet-5-6 on CLI 2.1.333   (mirror cell)
      X55o  claude-sonnet-5-5 on CLI 2.1.333   (optional; runs only with a separate go)
Run names: {env}-a-c3{CELL}-r{rep}; never collide with the C3 cells L, R7, RA, L0, R70.
"""
import sys

CELLS = {"X55n": ("claude-sonnet-5-5", False), "X56o": ("claude-sonnet-5-6", True), "X55o": ("claude-sonnet-5-5", True)}
env, rep, cell = sys.argv[1], int(sys.argv[2]), sys.argv[3]
MODEL_ID, OLD_CLI = CELLS[cell]
if OLD_CLI:
    sys.argv.append("--cli333")  # read at import time by drive_amend1_fix1 (puts CLI 2.1.333 first on PATH)

import os  # noqa: E402
import drive_live as d  # noqa: E402  (frozen)
import drive_amend1_fix1 as f  # noqa: E402  (frozen; sets DISABLE_AUTOUPDATER)

assert d.FLAGS[:2] == ["--model", "sonnet"] and f.MODEL == "sonnet"
d.FLAGS[1] = d.MODEL = f.MODEL = MODEL_ID      # f.turn() -> run_turn_claude(..., MODEL) reads f.MODEL
f.CONDS[cell] = f.CONDS["RA"]                   # resumed/resumed/change, identical to RA
assert f.CONDS[cell][2] is True

if __name__ == "__main__":
    f.assert_isolated()
    os.environ["GIT_CEILING_DIRECTORIES"] = str(f.PROJECTS)
    f.PROJECTS.mkdir(parents=True, exist_ok=True)
    f.stage_b2(env, cell, rep)
