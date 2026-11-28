from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rate_and_round_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 2600
    assert quote("A", 20.01) == 2680
    assert quote("C", 18) == 4750


def test_quote_rejects_over_limit_and_unknown_zone():
    for zone, weight in (("A", 30.01), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
