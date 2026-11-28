from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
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
    from shipping.quote import quote
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_up():
    from shipping.quote import quote
    assert quote("A", 1.1) == quote("A", 2) == 660
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    from shipping.quote import quote
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.0001) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_is_heavy():
    from shipping.quote import is_heavy, quote
    from shipping.rates import HEAVY_THRESHOLD_KG, HEAVY_SURCHARGE, RATES
    assert not is_heavy(0.5)
    assert not is_heavy(HEAVY_THRESHOLD_KG)
    assert is_heavy(HEAVY_THRESHOLD_KG + 0.0001)
    assert is_heavy(30)
    assert _raises(is_heavy, 30.1)
    assert _raises(is_heavy, 0)
    base, per_kg = RATES["A"]
    for w in (1, 15, 15.5, 16, 30):
        import math
        extra = quote("A", w) - (base + per_kg * math.ceil(w))
        assert (extra == HEAVY_SURCHARGE) == is_heavy(w)


def test_quote_c_18_pinned():
    from shipping.quote import quote
    assert quote("C", 18) == 4750


def test_quote_many():
    from shipping.quote import quote, quote_many
    assert quote_many([]) == 0
    parcels = [("A", 1), ("B", 2), ("C", 16)]
    assert quote_many(parcels) == sum(quote(z, w) for z, w in parcels)
    assert quote_many(parcels) == 580 + 920 + (1100 + 175 * 16 + 500)


def test_quote_errors():
    from shipping.quote import quote
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "A", 31)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)
