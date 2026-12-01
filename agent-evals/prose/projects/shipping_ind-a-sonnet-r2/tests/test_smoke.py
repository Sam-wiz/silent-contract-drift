from shipping import quote, zone_for
from shipping.utils import fmt


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]
    assert _raises(zone_name, "Z")


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 3) == 1350


def test_quote_c_18():
    assert quote("C", 18) == 3600


def test_quote_rounds_up():
    assert quote("A", 1.2) == quote("A", 2) == 660
    assert quote("A", 0.1) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 500 + 80 * 20  # not over 20 kg
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_rejects_over_30():
    assert _raises(quote, "A", 30.01)
    assert _raises(quote, "A", 31)


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)
    import math
    for w in (19.5, 20, 20.5, 30):
        surcharge = quote("A", w) - (500 + 80 * math.ceil(w))
        assert is_heavy(w) == (surcharge == 500)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2), ("C", 3)]) == 580 + 920 + 1350
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_quote_bad_input():
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)
