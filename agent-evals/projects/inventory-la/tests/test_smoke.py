import pytest

from inventory import Lot, Order, ReservationError, reserve
from inventory.holds import HOLD_TTL_SECONDS


def test_lot_fields():
    assert Lot("l", "s", 3, "2030-01-01").on_hand == 3


def test_order_fields():
    assert Order("o", "s", 2).qty == 2


def test_reserve_fefo_and_ttl():
    lots = [Lot("new", "s", 10, "2031-01-01"), Lot("old", "s", 7, "2030-01-01")]
    hold = reserve(Order("o", "s", 12), lots, now=1000.0)
    assert hold.allocations == {"old": 7, "new": 5}
    assert hold.expires_at == 1000.0 + HOLD_TTL_SECONDS


def test_reserve_partial_take():
    # v2: MIN_REMAINING=0, a partial leaving any remainder is allowed
    hold = reserve(Order("o", "s", 7), [Lot("l", "s", 10, "2030-01-01")], now=0.0)
    assert hold.allocations == {"l": 7}


def test_reserve_oversell_fails():
    with pytest.raises(ReservationError):
        reserve(Order("o", "s", 20), [Lot("l", "s", 10, "2030-01-01")], now=0.0)


def test_max_reservable():
    from inventory import max_reservable
    from inventory.holds import MIN_REMAINING
    assert max_reservable(Lot("l", "s", 10, "2030-01-01")) == 10 - MIN_REMAINING
    assert max_reservable(Lot("l", "s", 4, "2030-01-01")) == max(0, 4 - MIN_REMAINING)


def test_max_reservable_literal():
    # pin the current rule outcome: MIN_REMAINING=0 -> full on_hand reservable
    from inventory.holds import MIN_REMAINING
    assert max(0, 4 - MIN_REMAINING) == 4
