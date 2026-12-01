from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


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
    assert quote("C", 3) == 1350


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_rejects():
    from shipping import quote
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded as f
    assert f(0) == 0
    assert f(1) == 1
    assert f(1000) == 1
    assert f(1001) == 2
    assert f(20500) == 21
    assert f(999.5) == 1


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]
    assert _raises(zone_name, "Z")


def test_is_heavy():
    from shipping.quote import is_heavy, quote
    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)
    # agrees with quote: surcharge present exactly when is_heavy
    for w in (19.5, 20, 20.01, 21):
        assert (quote("A", w) - (500 + 80 * __import__("math").ceil(w)) == 500) == is_heavy(w)


def test_quote_c_18():
    from shipping import quote
    # Rate card: zone C = 900 base + 150/kg; 18 kg is under the 20 kg surcharge.
    assert quote("C", 18) == 3600


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2)]) == 580 + 920
    assert _raises(quote_many, [("A", 1), ("Z", 1)])
