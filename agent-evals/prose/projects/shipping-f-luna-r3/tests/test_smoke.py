from shipping import quote, zone_for
from shipping.rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt


def assert_raises_value_error(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_rate_card():
    assert RATES == {
        "A": {"base_cents": 500, "per_kg_cents": 80},
        "B": {"base_cents": 700, "per_kg_cents": 110},
        "C": {"base_cents": 1100, "per_kg_cents": 175},
    }
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920


def test_quote_heavy_surcharge_boundary():
    assert quote("C", 15) == 3725
    assert quote("C", 15.01) == 4400


def test_quote_zone_c_18_kg():
    assert quote("C", 18) == 4750


def test_quote_maximum_weight():
    assert quote("A", 30) == 3400
    assert_raises_value_error(lambda: quote("A", 30.01))


def test_quote_rejects_unknown_zone_and_negative_weight():
    assert_raises_value_error(lambda: quote("D", 1))
    assert_raises_value_error(lambda: quote("A", -0.1))
