from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_uses_zone_rate_and_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100


def test_quote_adds_heavy_surcharge_over_15_kg():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_rejects_over_limit_and_unknown_zone():
    for zone, weight in (("A", 30.01), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")


def test_quote_many_sums_parcel_quotes():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("C", 0)]) == 1680


def test_quote_zone_c_18_kg_rate_card_total():
    assert quote("C", 18) == 4750
