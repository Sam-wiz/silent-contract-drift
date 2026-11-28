import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.1)
    assert is_heavy(30)
    for w in (1, 20, 20.1, 25, 30):
        assert (quote("A", w) - (500 + 80 * math.ceil(w)) == HEAVY_SURCHARGE) == is_heavy(w)


def test_quote_c_18kg():
    assert quote("C", 18) == 3600


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2), ("C", 20.5)]) == 580 + 920 + quote("C", 20.5)
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "Z")


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500.5) == 3
    assert _raises(grams_to_kg_rounded, -1)


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 10) == 2400


def test_quote_rounds_up():
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.2) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_rejects_bad_input():
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "A", 31)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_rates_match_card():
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (900, 150)}
    assert (HEAVY_THRESHOLD_KG, HEAVY_SURCHARGE, MAX_WEIGHT_KG) == (20, 500, 30)
