from shipping import quote, zone_for
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_up_in_all_zones():
    assert quote("A", 1.1) == 660
    assert quote("B", 1.1) == 920
    assert quote("C", 1.1) == 1450


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_zone_c_at_18_kg():
    assert quote("C", 18) == 4750


def test_quote_weight_limit():
    assert quote("C", 30) == 6850
    try:
        quote("C", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected a ValueError for a parcel over 30 kg")


def test_quote_many_prices_each_parcel():
    assert quote_many([]) == 0
    assert quote_many([("A", 15), ("C", 15.01)]) == 6100
