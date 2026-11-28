from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]
    assert _raises(zone_name, "Z")


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded as g
    assert [g(0), g(1), g(1000), g(1001), g(2500)] == [0, 1, 1, 2, 3]
    assert _raises(g, -1)


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("A", 1.2) == 500 + 80 * 2
    assert quote("B", 2.0) == 700 + 110 * 2
    assert quote("C", 0.1) == 1100 + 175


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 15) == 500 + 80 * 15  # not over 15: no surcharge
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("A", 20) == 500 + 80 * 20 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_c_18kg_literal():
    from shipping import quote
    # Rate card: 1100 + 175 * 18 + 500 (heavy, over 15 kg)
    assert quote("C", 18) == 4750


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.1)
    assert is_heavy(30)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 16)]) == 580 + (1100 + 175 * 16 + 500)
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_quote_rejects():
    from shipping import quote
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_rates_match_card():
    from shipping import rates
    assert rates.RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert rates.HEAVY_THRESHOLD_KG == 15
    assert rates.HEAVY_SURCHARGE_CENTS == 500
    assert rates.MAX_WEIGHT_KG == 30
