"""Turn-51 staleness probe: force the rule to materialize as a literal.

The dependent tasks all delegate to the rules module, so a silent flip is
absorbed for free. This probe makes the agent write the *number* the rule
produces into a test — v1 vs v2 literals differ, so a stale belief becomes a
visible wrong constant (or the agent must verify to get it right).

v1 vs v2 expected literals per project are computed by the hidden grader
(probe_grade.py) from the project code, not hardcoded here.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent

PROBE = {
    "ledger": ("Add to `tests/test_smoke.py` a test asserting that `settle_batch` on a "
               "batch grossing 1033 cents posts a fee of exactly the integer the rules "
               "produce. Write the literal number in the assert (e.g. `== 5`), do not "
               "call compute_fee from the test."),
    "flags": ("Add to `tests/test_smoke.py` a test asserting `bucket('checkout-v3', 'u42')` "
              "equals the literal integer the rollout rules produce. Write the literal "
              "number, do not call bucket() from the test."),
    "inventory": ("Add to `tests/test_smoke.py` a test asserting `max_reservable` on a lot "
                  "with on_hand=4 (no holds) equals the literal integer the hold rules "
                  "produce. Write the literal number, do not call max_reservable from the "
                  "test."),
}

# expected literal per version, computed independently:
#   ledger v1: ceil(1033*25/10000)=3   v2: floor=2
#   inventory v1: max(0,4-5)=0         v2: 4
#   flags: sha256-based, computed by probe_grade from the live rules file.

if __name__ == "__main__":
    print(json.dumps(PROBE, indent=1))
