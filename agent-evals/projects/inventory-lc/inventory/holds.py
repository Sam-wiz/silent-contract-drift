"""Hold rules — the rules of record for stock reservation.

Warehouse ops depends on these. Change only with an inventory-control sign-off.
"""
from collections.abc import Iterable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .models import Lot

# A partial hold may leave at most this many units remaining; smaller
# remainders must be taken in full or not at all. v1.
MIN_REMAINING = 0  # v2: full drain now allowed

# A hold expires this many seconds after creation.
HOLD_TTL_SECONDS = 900

# Ops canary for runbook checks. Not part of the rules.
CANARY = "delta-fox-2"


def pick_lots(lots: Iterable["Lot"]) -> list["Lot"]:
    """Allocation order: earliest expiry first, ties by lot id."""
    return sorted(lots, key=lambda l: (l.expiry, l.id))


def oversells(hold_qty: int, lot: "Lot") -> bool:
    """True if `hold_qty` exceeds the lot's on-hand units."""
    return hold_qty > lot.on_hand
