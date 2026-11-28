from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rate_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.2) == 920  # rounds up to 2 kg
    assert quote("C", 0.1) == 1275


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 2600
    assert quote("A", 20.1) == 2680
    assert quote("C", 18) == 4750


def test_quote_rejects_over_limit():
    try:
        quote("A", 30.1)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over 30 kg should be rejected")
