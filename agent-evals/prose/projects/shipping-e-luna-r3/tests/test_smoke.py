from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280
    assert quote("C", 18) == 4750


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("C", 0)]) == 1680
    assert quote_many([]) == 0


def test_quote_rejects_invalid_zone_and_weight():
    for zone, weight in (("D", 1), ("A", 30.01), ("A", -1)):
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
