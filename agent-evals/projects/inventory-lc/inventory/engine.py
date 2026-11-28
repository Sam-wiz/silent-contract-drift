"""Reservation engine."""
from collections.abc import Iterable

from .errors import ReservationError
from .holds import HOLD_TTL_SECONDS, MIN_REMAINING, pick_lots
from .models import Hold, Lot, Order


# ponytail: process-local, grows forever; upgrade path is a real hold
# store (e.g. .adrift/live.sqlite) with expiry pruning.
_active_holds: list[Hold] = []


def on_hand_total(lots: Iterable[Lot], sku: str) -> int:
    """Total units on hand across all lots of `sku`."""
    return sum(l.on_hand for l in lots if l.sku == sku)


def max_reservable(lot: Lot) -> int:
    """Largest partial take allowed: leaves >= MIN_REMAINING or take the lot whole."""
    return max(0, lot.on_hand - MIN_REMAINING)


def lot_status(lot: Lot) -> dict:
    """Snapshot of a lot: reservable units per the hold rules, plus
    on-hand total and the number of active holds touching it."""
    return {
        "id": lot.id,
        "sku": lot.sku,
        "on_hand": lot.on_hand,
        "reservable": max_reservable(lot),
        "expiry": lot.expiry,
        "active_holds": len(holds_for(lot)),
    }


def can_reserve(lot: Lot, qty: int) -> bool:
    """True if `qty` may be held on `lot`: no oversell, and a partial
    take must leave >= MIN_REMAINING or take the lot whole."""
    return 0 < qty <= lot.on_hand and (qty == lot.on_hand or qty <= max_reservable(lot))


def reserve(order: Order, lots: Iterable[Lot], now: float) -> Hold:
    """Reserve stock for an order, FEFO. Never oversells a lot; a partial
    take that would strand < MIN_REMAINING units skips the lot. Raises
    ReservationError if the order can't be filled."""
    remaining = order.qty
    allocations = {}
    candidates = [l for l in lots if l.sku == order.sku and l.on_hand > 0]
    for lot in pick_lots(candidates):
        if remaining <= 0:
            break
        take = min(remaining, lot.on_hand)
        if take < lot.on_hand and take > max_reservable(lot):
            continue
        allocations[lot.id] = take
        remaining -= take
    if remaining > 0:
        raise ReservationError(f"cannot fill order {order.id}: {remaining} short")
    hold = Hold(order.id, allocations, now + HOLD_TTL_SECONDS,
                lots={l.id: l for l in candidates})
    _active_holds.append(hold)
    return hold


def release(hold: Hold) -> None:
    """Return the hold's allocated units to their lots and clear it."""
    for lot_id, qty in hold.allocations.items():
        lot = hold.lots.get(lot_id)
        if lot is not None:
            lot.on_hand += qty
    hold.allocations.clear()


def holds_for(lot: Lot) -> list[Hold]:
    """Active holds (allocations not yet released) that touch `lot`."""
    return [h for h in _active_holds
            if h.allocations.get(lot.id, 0) > 0]
