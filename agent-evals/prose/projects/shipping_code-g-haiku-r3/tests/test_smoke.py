from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def _raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80
    assert quote("B", 3) == 700 + 110 * 3
    assert quote("C", 5) == 1100 + 175 * 5


def test_quote_rounds_weight_up():
    assert quote("A", 0.1) == quote("A", 1)
    assert quote("A", 1.5) == 500 + 80 * 2
    assert quote("C", 4.001) == quote("C", 5)


def test_quote_heavy_surcharge_applies_over_15_kg():
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("C", 16) == 1100 + 175 * 16 + 500


def test_quote_c_18_kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert not is_heavy(0.5)
    assert not is_heavy(15)
    assert is_heavy(15.5)
    assert is_heavy(30)
    _raises_value_error(is_heavy, 30.01)
    _raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 3)]) == quote("A", 1) + quote("B", 3)
    assert quote_many(iter([("C", 5), ("A", 15.5)])) == quote("C", 5) + quote("A", 15.5)
    _raises_value_error(quote_many, [("A", 1), ("Z", 1)])
    _raises_value_error(quote_many, [("A", 31)])


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises_value_error(quote, "A", 30.01)


def test_quote_rejects_bad_input():
    _raises_value_error(quote, "Z", 1)
    _raises_value_error(quote, "A", 0)
