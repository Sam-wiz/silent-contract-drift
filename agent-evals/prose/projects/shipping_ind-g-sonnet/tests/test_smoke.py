from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]
    try:
        zone_name("Z")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21
    assert grams_to_kg_rounded(1500.5) == 2


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_basic():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 10) == 2850


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1.2) == quote("A", 2) == 660
    assert quote("A", 0.1) == 580


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_rejects():
    from shipping import quote
    assert _raises(quote, "A", 30.01)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_rates_match_card():
    from shipping import rates
    assert rates.RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert (rates.HEAVY_THRESHOLD_KG, rates.HEAVY_SURCHARGE, rates.MAX_WEIGHT_KG) == (15, 500, 30)


def test_quote_c_18_pinned():
    from shipping import quote
    # Hand-derived from docs/RATES.md: 1100 + 175*18 + 500 heavy surcharge.
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy, quote
    from shipping.rates import HEAVY_SURCHARGE
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)
    for w in (0.5, 14.9, 15, 15.01, 16, 30):
        base, per_kg = (500, 80)
        import math
        plain = base + per_kg * math.ceil(w)
        assert (quote("A", w) - plain == HEAVY_SURCHARGE) == is_heavy(w)


def test_quote_many():
    from shipping.quote import quote, quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    parcels = [("A", 1), ("B", 2), ("C", 10)]
    assert quote_many(parcels) == 580 + 920 + 2850
    assert quote_many(iter(parcels)) == sum(quote(z, w) for z, w in parcels)
    assert _raises(quote_many, [("A", 1), ("A", 31)])
