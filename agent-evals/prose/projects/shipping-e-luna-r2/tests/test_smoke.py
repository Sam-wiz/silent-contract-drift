from shipping import zone_for
from shipping import quote
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_WEIGHT_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_rates_match_rate_card():
    assert RATES == {
        "A": {"base": 500, "per_kg": 80},
        "B": {"base": 700, "per_kg": 110},
        "C": {"base": 1100, "per_kg": 175},
    }
    assert HEAVY_SURCHARGE_CENTS == 500
    assert HEAVY_WEIGHT_KG == 15
    assert MAX_WEIGHT_KG == 30


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660
    assert quote("B", 2.2) == 1030


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_surcharge_only_over_15kg():
    assert quote("C", 15) == 3725
    assert quote("C", 15.01) == 4400


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("B", 2.2), ("C", 15.01)]) == 6010


def test_quote_rejects_weight_over_limit():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for weight over 30 kg")


def test_quote_rejects_unknown_zone():
    try:
        quote("D", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for unknown zone")
