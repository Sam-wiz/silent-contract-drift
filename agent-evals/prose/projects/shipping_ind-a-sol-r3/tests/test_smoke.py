from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_zone_rates_and_rounding():
    assert quote("A", 1.25) == 660
    assert quote("B", 1.25) == 920
    assert quote("C", 1.25) == 1200


def test_quote_zone_c_at_18_kg():
    assert quote('C', 18) == 4750


def test_quote_heavy_surcharge():
    assert quote("A", 19.99) == 2100
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_weight_limit():
    assert quote("C", 30) == 5900
    try:
        quote("C", 30.01)
    except ValueError:
        return
    raise AssertionError("Expected ValueError for a parcel over 30 kg")
