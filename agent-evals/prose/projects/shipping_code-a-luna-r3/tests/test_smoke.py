from shipping import zone_for
from shipping import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_prices_by_zone():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.2) == 1275


def test_quote_heavy_surcharge_and_maximum():
    assert quote("A", 20) == 2600
    assert quote("A", 20.1) == 2680
    assert quote("C", 30) == 6850
    assert quote("C", 18) == 4750


def test_quote_rejects_invalid_zone_and_overweight_parcels():
    for zone, weight in (("D", 1), ("A", 30.01), ("A", -0.1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
