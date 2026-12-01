from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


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
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20001) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("zone_name('D') should raise ValueError")


def test_rates_match_rate_card():
    # docs/RATES.md: A 500/80, B 700/110, C 900/150
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (900, 150)}
    assert HEAVY_THRESHOLD_KG == 20
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_basic():
    assert quote("A", 1) == 500 + 80
    assert quote("B", 1) == 700 + 110
    assert quote("C", 1) == 900 + 150
    assert quote("C", 5) == 900 + 150 * 5


def test_quote_rounds_weight_up():
    # 0.5 kg bills as 1 kg; 2.01 kg bills as 3 kg
    assert quote("A", 0.5) == quote("A", 1)
    assert quote("B", 2.01) == 700 + 110 * 3
    assert quote("B", 2) == 700 + 110 * 2


def test_quote_heavy_surcharge_boundary():
    # exactly 20 kg: no surcharge
    assert quote("A", 20) == 500 + 80 * 20
    # just over 20 kg rounds to 21 kg: surcharge applies
    assert quote("A", 20.01) == 500 + 80 * 21 + 500
    assert quote("C", 21) == 900 + 150 * 21 + 500


def test_quote_max_weight():
    # exactly 30 kg is accepted
    assert quote("B", 30) == 700 + 110 * 30 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(20) is False      # exactly 20 kg: no surcharge
    assert is_heavy(20.01) is True    # rounds to 21 kg
    assert is_heavy(30) is True
    # same validation as quote()
    assert _raises(is_heavy, 30.01)
    assert _raises(is_heavy, 0)


def test_quote_c_18kg_literal():
    # 900 + 150 * 18 = 3600 cents; 18 kg is under the heavy threshold
    assert quote("C", 18) == 3600


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    parcels = [("A", 1), ("B", 2.01), ("C", 21)]
    assert quote_many(parcels) == quote("A", 1) + quote("B", 2.01) + quote("C", 21)
    assert quote_many(iter([("C", 30)])) == quote("C", 30)


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_rejects_over_max_weight():
    assert _raises(quote, "A", 30.01)
    assert _raises(quote, "C", 31)


def test_quote_rejects_unknown_zone():
    assert _raises(quote, "D", 1)


def test_quote_rejects_non_positive_weight():
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)
