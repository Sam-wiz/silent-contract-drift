from shipping import quote, zone_for
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quotes_round_weight_up_and_use_zone_rates():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2) == 1450


def test_heavy_surcharge_only_applies_over_15_kg():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280
    assert quote("C", 18) == 4750


def test_weight_limit():
    assert quote("C", 30) == 6850
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over 30 kg should be rejected")


def test_quote_many_sums_parcel_quotes():
    assert quote_many([("A", 1), ("C", 2)]) == 2030
