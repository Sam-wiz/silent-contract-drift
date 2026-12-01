from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(KeyError, zone_name, "Z")


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError("expected %s" % exc.__name__)


def test_quote_basic():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 3) == 1100 + 175 * 3


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_c_18_pinned():
    from shipping import quote
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy, quote
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)
    import math
    for w in (1, 15, 15.01, 30):
        surcharge = quote("A", w) - (500 + 80 * math.ceil(w))
        assert (surcharge == 500) == is_heavy(w)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2), ("C", 16)]) == 580 + 920 + (1100 + 175 * 16 + 500)
    _raises(ValueError, quote_many, [("A", 1), ("A", 31)])


def test_quote_rejects_overweight_and_bad_input():
    from shipping import quote
    _raises(ValueError, quote, "A", 30.01)
    _raises(ValueError, quote, "Z", 1)
    _raises(ValueError, quote, "A", 0)
