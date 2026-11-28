import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    assert _raises(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "D")


def test_rates_match_rate_card():
    # docs/RATES.md (rev. 2026-09): A 500/80, B 700/110, C 1100/175; surcharge 500 over 15 kg; max 30 kg.
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert HEAVY_SURCHARGE_CENTS == 500
    assert HEAVY_THRESHOLD_KG == 15
    assert MAX_WEIGHT_KG == 30


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80
    assert quote("B", 3) == 700 + 3 * 110
    assert quote("C", 5) == 1100 + 5 * 175


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 500 + 2 * 80
    assert quote("C", 0.5) == 1100 + 1 * 175
    assert quote("A", 15.0) == 500 + 15 * 80  # exactly 15 kg: no surcharge


def test_quote_heavy_surcharge_over_15kg():
    assert quote("A", 15.01) == 500 + 16 * 80 + 500
    assert quote("B", 25) == 700 + 25 * 110 + 500
    assert quote("C", 30) == 1100 + 30 * 175 + 500


def test_is_heavy():
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(1) is False
    # is_heavy agrees with whether quote() adds the surcharge
    for w in (1, 14.5, 15, 15.01, 20, 30):
        base = quote("B", w)
        expected_no_surcharge = 700 + math.ceil(w) * 110
        assert (base != expected_no_surcharge) == is_heavy(w)


def test_quote_c_18kg_literal():
    # Rate card (rev. 2026-09): C base 1100 + 18 kg x 175 + 500 heavy surcharge.
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 5)]) == quote("A", 1) + quote("C", 5)
    assert quote_many([("B", 20)]) == quote("B", 20)
    assert _raises(quote_many, [("A", 1), ("D", 1)])
    assert _raises(quote_many, [("A", 31)])


def test_quote_rejects_invalid_input():
    assert _raises(quote, "D", 1)
    assert _raises(quote, "A", 30.5)
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)
