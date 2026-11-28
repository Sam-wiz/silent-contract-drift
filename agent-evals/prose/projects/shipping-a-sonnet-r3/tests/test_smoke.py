from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def _raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 700 + 220
    assert quote("C", 10) == 1100 + 1750


def test_quote_rounds_up():
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_rejects_overweight_and_bad_input():
    assert _raises(lambda: quote("A", 30.01), ValueError)
    assert _raises(lambda: quote("Z", 1), ValueError)
    assert _raises(lambda: quote("A", 0), ValueError)


def test_rates_match_card():
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert (HEAVY_THRESHOLD_KG, HEAVY_SURCHARGE, MAX_WEIGHT_KG) == (15, 500, 30)


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)
    assert is_heavy(16) and quote("A", 16) == 500 + 80 * 16 + 500


def test_quote_c_18kg_matches_card():
    # RATES.md (2026-09): 1100 + 175 * 18 + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2), ("C", 16)]) == (
        quote("A", 1) + quote("B", 2) + quote("C", 16)
    )
    assert _raises(lambda: quote_many([("A", 1), ("A", 31)]), ValueError)


def test_zone_name():
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_fmt():
    assert fmt(1234) == "$12.34"
