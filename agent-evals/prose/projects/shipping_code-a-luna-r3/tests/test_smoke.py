from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_prices_by_zone_and_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920  # billed as 2 kg
    assert quote("C", 2) == 1450


def test_quote_heavy_surcharge_and_maximum_weight():
    assert quote("A", 20) == 2600
    assert quote("A", 20.01) == 2680  # billed as 21 kg plus surcharge
    assert quote("A", 30) == 3400


def test_quote_zone_c_18kg_rate_card_price():
    assert quote("C", 18) == 4750


def test_quote_rejects_unsupported_zone_and_overweight_parcel():
    for zone, weight in (("D", 1), ("A", 30.01)):
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
