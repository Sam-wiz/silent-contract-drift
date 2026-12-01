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


def test_quote_heavy_surcharge_boundary():
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960


def test_quote_max_weight_boundary():
    assert quote("C", 30) == 6850
    try:
        quote("C", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight above maximum should be rejected")


def test_quote_many():
    assert quote_many([("A", 1), ("B", 2)]) == 1500
    assert quote_many([]) == 0


def test_zone_c_18kg_quote():
    assert quote("C", 18) == 4750
