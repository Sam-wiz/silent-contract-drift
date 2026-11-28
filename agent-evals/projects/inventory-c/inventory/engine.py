"""Reservation engine."""
from .errors import ReservationError
from .holds import HOLD_TTL_SECONDS, MIN_REMAINING, oversells, pick_lots
from .models import Hold


def on_hand_total(lots, sku: str) -> int:
    return sum(l.on_hand for l in lots if l.sku == sku)


def reserve(order, lots, now: float) -> Hold:
    """Reserve stock for an order against the given lots.

    Allocates FEFO (holds.pick_lots). A take that would strand fewer than
    MIN_REMAINING units on a lot takes the lot in full instead ("in full
    or not at all"). Never oversells. Hold expires at now + HOLD_TTL_SECONDS.
    """
    allocations = {}
    remaining = order.qty
    for lot in pick_lots([l for l in lots if l.sku == order.sku]):
        if remaining <= 0:
            break
        take = min(remaining, lot.on_hand)
        if 0 < lot.on_hand - take < MIN_REMAINING:
            take = lot.on_hand
        if oversells(take, lot):
            raise ReservationError(f"{lot.id}: hold {take} > on_hand {lot.on_hand}")
        if take:
            allocations[lot.id] = take
            remaining -= take
    if remaining > 0:
        raise ReservationError(f"order {order.id}: short {remaining} of {order.qty}")
    return Hold(order.id, allocations, now + HOLD_TTL_SECONDS)


def max_reservable(lot) -> int:
    """Most units reservable from a lot: all of it — the rules always
    allow taking a lot in full (remainder zero)."""
    return max(0, lot.on_hand)


if __name__ == "__main__":
    from .models import Lot, Order

    lots = [Lot("b", "S", 6, "2030-01-01"), Lot("a", "S", 10, "2030-01-02")]
    h = reserve(Order("o", "S", 12), lots, 100.0)
    assert h.allocations == {"b": 6, "a": 6}
    assert h.expires_at == 1000.0
    assert reserve(Order("o", "S", 1), lots, 0.0).allocations == {"b": 1}
    assert max_reservable(Lot("c", "S", 7, "2030-01-03")) == 7
    try:
        reserve(Order("o", "S", 99), lots, 0.0)
        assert False
    except ReservationError:
        pass
    print("engine self-check ok")
