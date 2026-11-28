from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_base():
    assert quote("A", 1) == 500 + 80
    assert quote("B", 2) == 700 + 2 * 110
    assert quote("C", 3) == 900 + 3 * 150


def test_quote_rounds_up():
    assert quote("A", 1.01) == quote("A", 2)
    assert quote("A", 1.0) == quote("A", 1)


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 500 + 20 * 80
    assert quote("A", 21) == 500 + 21 * 80 + 500
    assert quote("A", 20.1) == quote("A", 21)


def test_quote_over_limit():
    try:
        quote("A", 31)
    except ValueError:
        pass
    else:
        raise AssertionError("quote over 30 kg should raise")
    assert quote("A", 30) == 500 + 30 * 80 + 500


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 3600
