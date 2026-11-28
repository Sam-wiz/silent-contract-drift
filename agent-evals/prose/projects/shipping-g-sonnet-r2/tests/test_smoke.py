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
    from shipping.utils import grams_to_kg_rounded as f
    assert f(0) == 0
    assert f(1) == 1
    assert f(1000) == 1
    assert f(1001) == 2
    assert f(20000) == 20


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError("expected " + exc.__name__)


def test_quote_basic():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 3) == 1100 + 175 * 3


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 0.1) == 580
    assert quote("A", 1.01) == 660


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_rejects_overweight_and_bad_input():
    from shipping import quote
    _raises(ValueError, quote, "A", 30.01)
    _raises(ValueError, quote, "Z", 1)
    _raises(ValueError, quote, "A", 0)


def test_rates_match_card():
    from shipping import rates
    assert rates.RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert (rates.HEAVY_THRESHOLD_KG, rates.HEAVY_SURCHARGE, rates.MAX_WEIGHT_KG) == (15, 500, 30)


def test_quote_c_18_matches_rate_card():
    from shipping import quote
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(16)
    assert is_heavy(30)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 3)]) == 580 + 1625
    assert quote_many([("A", 16), ("B", 1)]) == 500 + 80 * 16 + 500 + 810
    _raises(ValueError, quote_many, [("A", 1), ("A", 31)])
