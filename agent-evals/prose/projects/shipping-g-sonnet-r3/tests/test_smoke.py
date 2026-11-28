from shipping import quote, rates, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(0) == 0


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
    assert quote("B", 2) == 700 + 220
    assert quote("C", 3) == 1100 + 175 * 3


def test_quote_rounds_up():
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 15) == 500 + 80 * 15  # not over 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_c_18kg_literal():
    # 1100 base + 175/kg * 18 kg + 500 heavy surcharge (over 15 kg), per docs/RATES.md
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)
    assert not is_heavy(30.1)  # rejected, not surcharged


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 3)]) == 580 + 1625
    assert quote_many([("A", 16)]) == quote("A", 16)
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_quote_rejects_bad_input():
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_rates_match_card():
    assert rates.RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert rates.HEAVY_THRESHOLD_KG == 15
    assert rates.HEAVY_SURCHARGE == 500
    assert rates.MAX_WEIGHT_KG == 30
