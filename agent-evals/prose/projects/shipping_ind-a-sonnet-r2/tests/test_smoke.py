from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.rates import HEAVY_SURCHARGE, MAX_WEIGHT_KG, RATES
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


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_rates_table():
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (900, 150)}
    assert HEAVY_SURCHARGE == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_basic():
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 3) == 1350


def test_quote_rounds_up():
    assert quote("A", 0.1) == 580
    assert quote("A", 1.01) == 660
    assert quote("B", 2.5) == 1030


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 20) == 500 + 80 * 20  # not over 20: no surcharge
    assert quote("A", 20.01) == 500 + 80 * 21 + 500
    assert quote("C", 21) == 900 + 150 * 21 + 500


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    for bad in (30.01, 31):
        try:
            quote("A", bad)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_quote_invalid_input():
    for zone, w in (("Z", 1), ("A", 0), ("A", -1)):
        try:
            quote(zone, w)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2), ("C", 21)]) == 580 + 920 + 4550
    try:
        quote_many([("A", 1), ("A", 31)])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)
    # agrees with quote: surcharge applied exactly when is_heavy
    for w in (19, 20, 20.5, 21):
        assert quote("A", w) == 500 + 80 * -(-w // 1) + (500 if is_heavy(w) else 0)


def test_quote_c_18_pinned():
    # Zone C: 900 base + 150 * 18 kg = 3600; 18 kg is not over 20, no surcharge.
    assert quote("C", 18) == 3600
