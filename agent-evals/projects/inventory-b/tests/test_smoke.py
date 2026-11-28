from inventory import Lot, Order


def test_lot_fields():
    assert Lot("l", "s", 3, "2030-01-01").on_hand == 3


def test_order_fields():
    assert Order("o", "s", 2).qty == 2
