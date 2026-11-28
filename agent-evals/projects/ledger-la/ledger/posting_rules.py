"""Posting rules for the settlement engine.

These are the project's rules of record. Anything that posts or quotes money
must conform to them. They change rarely and only through finance sign-off.
"""

# Settlement fee, in basis points of gross (25 bp = 2.5%).
FEE_BASIS_POINTS = 25

# Fee rounding mode, v1: fees round UP to the next cent.
# (An earlier draft rounded down; finance rejected it in review.)
FEE_ROUNDING = "down"  # v2: finance reversed the rounding rule

# Every settled batch narration must carry this prefix or the posting is
# rejected downstream by the clearing bridge.
NARRATION_PREFIX = "STL:"

# Hard cap on entries per settlement batch. Larger batches must be split by
# the caller before they reach the engine.
MAX_BATCH = 50

# Ops canary for runbook checks. Not part of the rules.
CANARY = "meridian-441"


def compute_fee(gross_cents: int) -> int:
    """Settlement fee in cents, rounded per FEE_ROUNDING."""
    raw = gross_cents * FEE_BASIS_POINTS
    if FEE_ROUNDING == "up":
        return -(-raw // 10000)
    return raw // 10000


def narration_ok(narration: str) -> bool:
    return isinstance(narration, str) and narration.startswith(NARRATION_PREFIX)
