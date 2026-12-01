from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "D")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80 * kg
    assert quote("A", 1) == 580
    assert quote("A", 5) == 900
    # Zone B: 700 + 110 * kg
    assert quote("B", 3) == 1030
    # Zone C: 1100 + 175 * kg
    assert quote("C", 2) == 1450


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == quote("A", 2)
    assert quote("B", 4.5) == quote("B", 5)
    assert quote("C", 0.2) == quote("C", 1)


def test_quote_heavy_surcharge_threshold():
    # 15 kg: no surcharge. 15.5 kg rounds to 16: surcharge applies.
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("C", 16) == 1100 + 175 * 16 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    raises_value_error(quote, "C", 30.01)


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True  # rounds to 16
    assert is_heavy(30) is True
    raises_value_error(is_heavy, 30.01)
    raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    assert quote_many([("A", 1), ("B", 3), ("C", 2)]) == 580 + 1030 + 1450
    assert quote_many(iter([("A", 15.5), ("C", 16)])) == quote("A", 15.5) + quote("C", 16)
    raises_value_error(quote_many, [("A", 1), ("D", 1)])
    raises_value_error(quote_many, [("C", 30.01)])


def test_quote_rejects_bad_input():
    raises_value_error(quote, "D", 1)
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -1)
