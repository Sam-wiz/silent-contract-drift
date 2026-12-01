from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 660


def test_quote_heavy_surcharge():
    assert quote("B", 21) == 3510


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_max_weight_boundary():
    assert quote("C", 30) == 6850


def test_quote_over_max_weight_rejected():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over MAX_KG should be rejected")
