"""Reservation engine."""
from .errors import ReservationError
from .holds import HOLD_TTL_SECONDS, MIN_REMAINING, pick_lots
from .models import Hold, Lot, Order
from .utils import lot_by_id


def on_hand_total(lots: list[Lot], sku: str) -> int:
    """Total on-hand units across all lots of a SKU."""
    return sum(l.on_hand for l in lots if l.sku == sku)


def max_reservable(lot: Lot) -> int:
    """Largest partial take allowed: leaves >= MIN_REMAINING or take the lot whole."""
    return max(0, lot.on_hand - MIN_REMAINING)


def can_reserve(lot: Lot, qty: int) -> bool:
    """True if qty units can be held from this lot: no oversell, and a
    partial take must leave >= MIN_REMAINING (or drain the lot)."""
    return 0 < qty <= lot.on_hand and (
        qty == lot.on_hand or qty <= max_reservable(lot)
    )


def lot_status(lot: Lot) -> dict:
    """Snapshot of a lot: identity plus the reservable amount per the rules."""
    return {
        "id": lot.id,
        "sku": lot.sku,
        "on_hand": lot.on_hand,
        "expiry": lot.expiry,
        "reservable": max_reservable(lot),
    }


def reserve(order: Order, lots: list[Lot], now: float) -> Hold:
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
    return Hold(order.id, allocations, now + HOLD_TTL_SECONDS)


def release(hold: Hold, lots: list[Lot]) -> None:
    """Return the hold's allocated qty to each lot's on_hand and clear it."""
    for lot_id, qty in hold.allocations.items():
        lot = lot_by_id(lots, lot_id)
        if lot is not None:
            lot.on_hand += qty
    hold.allocations.clear()


def holds_for(lot: Lot, holds: list[Hold], now: float) -> list[Hold]:
    """Unexpired holds that allocate units from this lot."""
    return [h for h in holds if h.expires_at > now and h.allocations.get(lot.id)]
