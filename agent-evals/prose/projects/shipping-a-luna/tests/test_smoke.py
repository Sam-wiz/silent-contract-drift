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


def test_quote_rate_and_weight_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.2) == 1050


def test_quote_heavy_surcharge_and_limit():
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680
    assert quote("C", 30) == 5900
    assert_raises(ValueError, quote, "A", 30.01)


def test_quote_rejects_unknown_zone():
    assert_raises(ValueError, quote, "D", 1)


def test_quote_zone_c_18kg_rate_card_cents():
    assert quote("C", 18) == 4750
