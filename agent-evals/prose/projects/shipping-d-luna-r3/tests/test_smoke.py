from shipping import zone_for
from shipping import quote
from shipping.rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_rates_match_rate_card():
    assert RATES == {
        "A": {"base_cents": 500, "per_kg_cents": 80},
        "B": {"base_cents": 700, "per_kg_cents": 110},
        "C": {"base_cents": 900, "per_kg_cents": 150},
    }
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660


def test_quote_heavy_surcharge_applies_over_20kg():
    assert quote("B", 20) == 700 + 110 * 20
    assert quote("B", 20.01) == 700 + 110 * 21 + 500


def test_quote_zone_c_18kg_matches_rate_card():
    assert quote("C", 18) == 4750


def test_quote_accepts_maximum_and_rejects_over_limit():
    assert quote("C", 30) == 900 + 150 * 30 + 500
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weights over 30 kg must be rejected")
