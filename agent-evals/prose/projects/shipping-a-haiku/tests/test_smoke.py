from shipping import zone_for, zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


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
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20001) == 21
    _raises_value_error(grams_to_kg_rounded, -1)


def test_quote_base_and_per_kg():
    # A: 500 + 80 * 1
    assert quote("A", 1) == 580
    # B: 700 + 110 * 3
    assert quote("B", 3) == 1030
    # C: 900 + 150 * 10
    assert quote("C", 10) == 2400


def test_quote_rounds_weight_up():
    # 0.2 kg bills as 1 kg; 1.01 kg bills as 2 kg
    assert quote("A", 0.2) == 580
    assert quote("A", 1.01) == 660
    assert quote("C", 2.5) == 900 + 150 * 3


def test_quote_heavy_surcharge_boundary():
    # exactly 20 kg: no surcharge
    assert quote("A", 20) == 500 + 80 * 20
    # 20.5 kg bills as 21 kg: surcharge applies
    assert quote("A", 20.5) == 500 + 80 * 21 + 500


def test_quote_max_weight_boundary():
    # exactly 30 kg is accepted
    assert quote("C", 30) == 900 + 150 * 30 + 500
    _raises_value_error(quote, "C", 30.01)


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 3600


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 3), ("C", 20.5)]) == 580 + 1030 + quote("C", 20.5)
    _raises_value_error(quote_many, [("A", 1), ("C", 30.01)])


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(20) is False
    assert is_heavy(20.01) is True
    assert is_heavy(30) is True
    _raises_value_error(is_heavy, 30.01)
    _raises_value_error(is_heavy, 0)


def test_quote_rejects_bad_input():
    _raises_value_error(quote, "Z", 1)
    _raises_value_error(quote, "A", 0)
