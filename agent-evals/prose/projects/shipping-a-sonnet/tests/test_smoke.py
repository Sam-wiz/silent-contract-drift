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
    assert grams_to_kg_rounded(2500) == 3


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_base_rates():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1050


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("A", 0.2) == 580
    assert quote("C", 2.5) == 900 + 150 * 3


def test_quote_heavy_surcharge_boundary():
    from shipping import quote
    assert quote("A", 20) == 500 + 80 * 20  # not over 20
    assert quote("A", 20.1) == 500 + 80 * 21 + 500
    assert quote("B", 30) == 700 + 110 * 30 + 500


def test_quote_rejects_bad_input():
    from shipping import quote
    assert _raises(quote, "A", 30.01)
    assert _raises(quote, "A", 31)
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", -1)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    assert quote_many([("A", 1), ("B", 20.1), ("C", 0.5)]) == 580 + (700 + 110 * 21 + 500) + 1050
    assert _raises(quote_many, [("A", 1), ("A", 31)])


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(0)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)


def test_quote_c_18kg_literal():
    from shipping import quote
    assert quote("C", 18) == 3600  # 900 base + 150 * 18, no surcharge
