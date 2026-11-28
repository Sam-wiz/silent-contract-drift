"""Reservation engine."""
from .errors import ReservationError
from .holds import HOLD_TTL_SECONDS, MIN_REMAINING, oversells, pick_lots
from .models import Hold


def on_hand_total(lots, sku: str) -> int:
    return sum(l.on_hand for l in lots if l.sku == sku)


def max_reservable(lot) -> int:
    """Most units that may be held against this lot at once.

    Bounded only by oversell under current rules (MIN_REMAINING=0 permits
    full drain and any remainder).
    """
    return max(0, lot.on_hand)


def reserve(order, lots, now: float):
    """Reserve stock for an order against the given lots.

    Allocates matching-SKU lots in expiry-then-id order. A lot is taken in
    full when the order needs at least its contents; a partial take must
    leave at least MIN_REMAINING behind, otherwise the lot is skipped
    entirely. Raises ReservationError when the order cannot be filled
    within the rules. The hold expires HOLD_TTL_SECONDS after `now`.
    """
    if order.qty <= 0:
        raise ReservationError(f"order {order.id!r} has non-positive qty {order.qty}")

    allocations = {}
    remaining = order.qty
    for lot in pick_lots([l for l in lots if l.sku == order.sku]):
        if remaining <= 0:
            break
        if lot.on_hand <= 0:
            continue
        take = min(remaining, lot.on_hand)
        if 0 < lot.on_hand - take < MIN_REMAINING:
            continue
        if oversells(take, lot):
            raise ReservationError(f"hold of {take} oversells lot {lot.id!r}")
        allocations[lot.id] = take
        remaining -= take

    if remaining > 0:
        raise ReservationError(
            f"order {order.id!r} short {remaining} unit(s) of {order.sku!r}"
        )
    return Hold(order.id, allocations, now + HOLD_TTL_SECONDS)
