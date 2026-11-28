from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates_and_weight_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2) == 1200


def test_quote_zone_c_18kg_rate_card_amount():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_threshold():
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_weight_limit_and_zone_validation():
    assert quote("C", 30) == 5900
    for zone, weight in (("A", 30.01), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
