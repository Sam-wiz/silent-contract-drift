from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote():
    assert quote("A", 1) == 580
    assert quote("B", 2.5) == 700 + 110 * 3
    assert quote("C", 21) == 1100 + 175 * 21 + 500
    assert quote("C", 16) == 1100 + 175 * 16 + 500
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("C", 18) == 4750


def test_quote_too_heavy():
    try:
        quote("A", 31)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
