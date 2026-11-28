from shipping import quote, zone_for
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660


def test_quote_zone_c_18kg_exact_cents():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_applies_over_threshold():
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960


def test_quote_many_sums_parcel_quotes():
    assert quote_many([("A", 1), ("C", 2)]) == 580 + 1450


def test_quote_rejects_weight_over_maximum():
    try:
        quote("C", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over MAX_KG should be rejected")
