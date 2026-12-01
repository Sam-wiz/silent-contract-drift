from shipping import zone_for
from shipping import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 20) == 3900
    assert quote("C", 18) == 3600


def test_quote_heavy_surcharge():
    assert quote("A", 20.01) == 2680
    assert quote("A", 30) == 3400


def test_quote_rejects_invalid_zone_and_weight():
    for zone, weight in (("D", 1), ("A", 0), ("A", -1), ("A", 30.01)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should raise ValueError")
