from shipping import zone_for
from shipping.quote import quote, quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rate_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100


def test_quote_heavy_surcharge():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 1780 + 500


def test_quote_weight_limit():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weights over 30 kg must be rejected")


def test_quote_many():
    assert quote_many([("A", 1), ("C", 2)]) == 580 + 1450


def test_zone_c_18kg_quote():
    assert quote("C", 18) == 4750
