from unittest import TestCase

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


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_surcharge_and_limit():
    assert quote("B", 15) == 2350
    assert quote("B", 15.1) == 2960
    assert quote("B", 20.1) == 3510
    assert quote("C", 30) == 6850
    with TestCase().assertRaises(ValueError):
        quote("C", 30.01)


def test_quote_rejects_invalid_inputs():
    with TestCase().assertRaises(ValueError):
        quote("D", 1)
    with TestCase().assertRaises(ValueError):
        quote("A", -1)


def test_quote_many():
    assert quote_many([("A", 1), ("C", 16)]) == 580 + 1100 + 175 * 16 + 500
