from shipping import zone_for
from shipping import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920  # rounds to 2 kg


def test_quote_heavy_surcharge_and_limit():
    assert quote("C", 20) == 3900
    assert quote("C", 20.01) == 4550
    assert quote("A", 30) == 3400


def test_zone_c_quote_at_18_kg():
    assert quote("C", 18) == 3600


def test_quote_rejects_invalid_inputs():
    for zone, weight in (("D", 1), ("A", 30.01), ("A", -1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
