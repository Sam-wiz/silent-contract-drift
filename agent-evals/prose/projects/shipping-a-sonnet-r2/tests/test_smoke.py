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
    assert quote("C", 10) == 2400


def test_quote_rounds_up():
    from shipping import quote

    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("A", 0.1) == 580


def test_quote_heavy_surcharge():
    from shipping import quote

    assert quote("A", 20) == 500 + 80 * 20  # not over 20
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_errors():
    from shipping import quote

    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)


def test_quote_c_18_rate_card():
    from shipping import quote

    # Zone C: 900 base + 150/kg x 18 kg, under 20 kg so no surcharge.
    assert quote("C", 18) == 3600


def test_is_heavy():
    from shipping.quote import is_heavy

    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # each parcel priced separately: own base, rounding, surcharge
    assert quote_many([("A", 1), ("B", 2), ("A", 20.5)]) == 580 + 920 + (500 + 80 * 21 + 500)
    assert _raises(quote_many, [("A", 1), ("A", 31)])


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
    assert grams_to_kg_rounded(2500.5) == 3
