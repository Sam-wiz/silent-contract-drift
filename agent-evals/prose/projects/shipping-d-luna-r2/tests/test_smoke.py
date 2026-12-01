from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates_rounding_and_surcharge():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 18) == 4750
    assert quote("C", 20) == 5100
    assert quote("C", 20.01) == 5275
    assert quote("A", 30) == 3400


def test_quote_rejects_invalid_zone_and_weight():
    for zone, weight in (("D", 1), ("A", 0), ("A", 30.01)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError("quote should reject invalid input")
