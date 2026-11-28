from shipping import zone_for
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name


def raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_quote_rounds_up_and_prices_per_zone():
    # zone A: 500 + 80/kg
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660  # rounds up to 2 kg
    assert quote("A", 0.5) == 580
    # zone B: 700 + 110/kg
    assert quote("B", 3) == 1030
    # zone C (revised 2026-09): 1100 + 175/kg
    assert quote("C", 2.2) == 1100 + 175 * 3


def test_quote_heavy_surcharge_threshold():
    # over 15 kg adds 500; exactly 15 kg does not
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 16) == 500 + 80 * 16 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    raises_value_error(quote, "C", 30.01)
    raises_value_error(quote, "A", 31)


def test_quote_rejects_bad_input():
    raises_value_error(quote, "D", 1)
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -2)
    raises_value_error(quote, "A", float("nan"))


def test_quote_c_18kg_literal():
    # 18 kg in zone C (heavy): 4750 cents per the rate card
    assert quote("C", 18) == 4750


def test_is_heavy():
    # threshold is 15 kg billed; exactly 15 is not heavy
    assert is_heavy(15) is False
    assert is_heavy(14.2) is False
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    raises_value_error(is_heavy, 30.01)
    raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 3), ("C", 2.2)]) == 580 + 1030 + (1100 + 175 * 3)
    assert quote_many([("A", 15.5)]) == quote("A", 15.5)
    raises_value_error(quote_many, [("A", 1), ("D", 1)])


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "D")
