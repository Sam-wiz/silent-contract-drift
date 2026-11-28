from shipping import quote, zone_for
from shipping.rates import HEAVY_SURCHARGE, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    from shipping.zones import zone_name

    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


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
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 500 + 80 * 20  # not over 20: no surcharge
    assert quote("A", 20.1) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_errors():
    for args in [("A", 30.1), ("A", 31), ("Z", 1), ("A", 0)]:
        try:
            quote(*args)
        except ValueError:
            continue
        raise AssertionError(f"expected error for {args}")


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded

    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2)]) == 580 + 920
    try:
        quote_many([("A", 1), ("A", 31)])
    except ValueError:
        pass
    else:
        raise AssertionError("expected error")


def test_is_heavy():
    from shipping.quote import is_heavy

    assert not is_heavy(20)
    assert is_heavy(20.1)
    assert is_heavy(30)
    assert not is_heavy(1)
    for w in (19.5, 20, 20.5, 30):
        assert (quote("A", w) - quote("A", 1) - 80 * (__import__("math").ceil(w) - 1) == 500) == is_heavy(w)


def test_quote_c_18():
    assert quote("C", 18) == 3600
