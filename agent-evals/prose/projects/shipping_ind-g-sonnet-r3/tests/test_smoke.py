from shipping import zone_for
from shipping.utils import fmt
from shipping.quote import quote


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_up():
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_c_18_pinned():
    # 1100 + 175 * 18 = 4250, plus 500 heavy surcharge (over 15 kg)
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy
    from shipping.rates import HEAVY_THRESHOLD_KG as T
    assert not is_heavy(T) and is_heavy(T + 0.1)
    assert quote("A", T + 0.1) - quote("A", T) == 80 + 500


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2)]) == 580 + 920
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_quote_rejects():
    assert _raises(quote, "A", 30.01)
    assert _raises(quote, "A", 31)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded as g
    assert [g(x) for x in (1, 1000, 1001, 2500, 0)] == [1, 1, 2, 3, 0]


def test_fmt():
    assert fmt(1234) == "$12.34"
