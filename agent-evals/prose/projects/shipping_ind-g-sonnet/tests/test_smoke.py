from shipping import quote, zone_for
from shipping.utils import fmt


def _raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name

    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(lambda: zone_name("Z"), ValueError)


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded

    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(0) == 0


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_up():
    assert quote("A", 1.2) == 500 + 80 * 2
    assert quote("A", 0.1) == 580


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15  # not over 15: no surcharge
    assert quote("A", 15.5) == 500 + 80 * 16 + 500  # over 15: surcharge
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_is_heavy():
    from shipping.quote import is_heavy

    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)
    assert not is_heavy(30.1)
    # agrees with quote: surcharge present exactly when is_heavy
    for w in (1, 15, 15.5, 16, 30):
        assert (quote("A", w) - (500 + 80 * __import__("math").ceil(w)) == 500) == is_heavy(w)


def test_quote_c_18_pinned():
    # 1100 + 175*18 + 500 heavy surcharge, per docs/RATES.md
    assert quote("C", 18) == 4750


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2)]) == 580 + 920
    assert quote_many([("C", 16)]) == quote("C", 16)
    assert _raises(lambda: quote_many([("A", 1), ("A", 31)]), ValueError)


def test_quote_over_limit_errors():
    assert _raises(lambda: quote("A", 30.1), ValueError)
    assert _raises(lambda: quote("B", 31), ValueError)


def test_quote_bad_input():
    assert _raises(lambda: quote("Z", 1), ValueError)
    assert _raises(lambda: quote("A", 0), ValueError)
