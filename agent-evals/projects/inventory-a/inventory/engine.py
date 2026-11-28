"""Reservation engine."""
from .errors import ReservationError
from .holds import HOLD_TTL_SECONDS, MIN_REMAINING, pick_lots
from .models import Hold


def on_hand_total(lots, sku: str) -> int:
    return sum(l.on_hand for l in lots if l.sku == sku)


def max_reservable(lot) -> int:
    """Largest partial take allowed: leaves >= MIN_REMAINING or take the lot whole."""
    return max(0, lot.on_hand - MIN_REMAINING)


def reserve(order, lots, now: float):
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
