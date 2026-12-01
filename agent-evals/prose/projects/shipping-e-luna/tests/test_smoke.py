from shipping import zone_for
from shipping import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660


def test_zone_c_quote_at_18_kg():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_and_limit():
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960
    assert quote("C", 30) == 6850
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over 30 kg should be rejected")


def test_quote_rejects_invalid_inputs():
    for zone, weight in (("D", 1), ("A", -0.1)):
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
