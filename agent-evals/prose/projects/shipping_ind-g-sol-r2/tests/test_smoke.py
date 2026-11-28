from shipping import quote, quote_many, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_up_in_each_zone():
    assert quote("A", 1.25) == 660
    assert quote("B", 1.25) == 920
    assert quote("C", 1.25) == 1450


def test_quote_heavy_surcharge():
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960


def test_quote_zone_c_at_18_kg():
    assert quote("C", 18) == 4750


def test_quote_weight_limit():
    assert quote("C", 30) == 6850
    try:
        quote("C", 30.01)
    except ValueError:
        return
    raise AssertionError("Expected a ValueError for a parcel over 30 kg")


def test_quote_many():
    assert quote_many([("B", 15.01), ("C", 1.25)]) == 4410
    assert quote_many([]) == 0
