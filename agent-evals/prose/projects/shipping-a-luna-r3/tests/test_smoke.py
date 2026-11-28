from shipping import quote, zone_for
from shipping.utils import fmt


def assert_raises(error_type, function, *args):
    try:
        function(*args)
    except error_type:
        return
    raise AssertionError(f"expected {error_type.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660


def test_quote_zone_rates():
    assert quote("B", 2) == 920
    assert quote("C", 2) == 1200


def test_quote_zone_c_18_kg():
    assert quote("C", 18) == 3600


def test_quote_heavy_surcharge_applies_over_20_kg():
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_rejects_weight_over_limit():
    assert_raises(ValueError, quote, "A", 30.01)


def test_quote_rejects_unknown_zone():
    assert_raises(ValueError, quote, "D", 1)
