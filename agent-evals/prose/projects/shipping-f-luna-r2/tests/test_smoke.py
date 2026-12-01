from shipping import zone_for
from shipping.quote import quote, quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660


def test_quote_zone_rates():
    assert quote("B", 2) == 920
    assert quote("C", 2) == 1450
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_and_limit():
    assert quote("A", 15) == 1700
    assert quote("A", 15.1) == 2280
    assert quote("A", 30) == 3400
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weights over 30 kg must be rejected")


def test_quote_many():
    assert quote_many([("A", 1), ("C", 2)]) == 2030
    assert quote_many([]) == 0
