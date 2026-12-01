from shipping import quote, zone_for, zone_name
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError from {fn.__name__}{args}")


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
    assert grams_to_kg_rounded(2500) == 3
    assert grams_to_kg_rounded(30000) == 30
    raises_value_error(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "D")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80 * kg
    assert quote("A", 1) == 580
    # Zone B: 700 + 110 * kg
    assert quote("B", 3) == 700 + 110 * 3
    # Zone C: 1100 + 175 * kg
    assert quote("C", 2) == 1100 + 175 * 2


def test_quote_rounds_weight_up():
    assert quote("A", 0.2) == quote("A", 1) == 580
    assert quote("B", 2.5) == quote("B", 3) == 1030
    assert quote("A", 1.0) == 580  # exact whole kg is not bumped up


def test_quote_heavy_surcharge_boundary():
    # Exactly 15 kg: no surcharge.
    assert quote("C", 15) == 1100 + 175 * 15
    # Just over 15 kg (rounds to 16): surcharge applies.
    assert quote("C", 15.5) == 1100 + 175 * 16 + 500
    assert quote("A", 16) == 500 + 80 * 16 + 500


def test_quote_zone_c_18kg_literal():
    # docs/RATES.md: 1100 + 175 * 18 + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    raises_value_error(quote, "A", 30.1)
    raises_value_error(quote, "A", 31)


def test_quote_rejects_bad_input():
    raises_value_error(quote, "D", 1)
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -1)


def test_is_heavy():
    assert is_heavy(0.2) is False
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(15.5) is True  # rounds to 16
    assert is_heavy(30) is True
    raises_value_error(is_heavy, 30.1)
    raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    # 580 + 1030 + 4400 (15.5 kg rounds to 16 and takes the surcharge)
    assert quote_many([("A", 1), ("B", 2.5), ("C", 15.5)]) == 580 + 1030 + (1100 + 175 * 16 + 500)
    assert quote_many(iter([("A", 1)])) == 580
    # One bad parcel fails the whole batch.
    raises_value_error(quote_many, [("A", 1), ("A", 31)])
