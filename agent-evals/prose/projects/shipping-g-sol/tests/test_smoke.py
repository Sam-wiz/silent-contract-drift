from shipping import quote, zone_for
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_up_in_each_zone():
    assert quote("A", 1.1) == 660
    assert quote("B", 1.1) == 920
    assert quote("C", 1.1) == 1450


def test_quote_heavy_surcharge_threshold():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_zone_c_at_18_kg():
    assert quote('C', 18) == 4750


def test_quote_weight_limit():
    assert quote("B", 30) == 4500
    try:
        quote("B", 30.01)
    except ValueError:
        return
    raise AssertionError("Expected parcels over 30 kg to be rejected")


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 15), ("A", 15.01), ("C", 1.1)]) == 5430
