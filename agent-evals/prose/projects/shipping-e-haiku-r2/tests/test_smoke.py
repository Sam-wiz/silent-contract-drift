from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def raises_value_error(fn, *args):
    # Local stand-in for pytest.raises so check.py runs without pytest.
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
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20001) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "D")


def test_quote_base_and_per_kg_by_zone():
    # base + per_kg * 1 kg
    assert quote("A", 1) == 500 + 80
    assert quote("B", 1) == 700 + 110
    assert quote("C", 1) == 1100 + 175
    # base + per_kg * 5 kg
    assert quote("A", 5) == 500 + 80 * 5
    assert quote("B", 5) == 700 + 110 * 5
    assert quote("C", 5) == 1100 + 175 * 5


def test_quote_rounds_weight_up_before_pricing():
    assert quote("A", 1.0) == quote("A", 1)
    assert quote("A", 1.01) == quote("A", 2)
    assert quote("C", 2.5) == quote("C", 3)


def test_heavy_surcharge_boundary():
    # exactly 15 kg: no surcharge
    assert quote("A", 15) == 500 + 80 * 15
    # just over 15 kg (rounds to 16): surcharge applies
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("A", 16) == 500 + 80 * 16 + 500


def test_quote_zone_c_18kg_matches_rate_card():
    assert quote("C", 18) == 4750


def test_max_weight_boundary():
    # exactly 30 kg is accepted
    assert quote("B", 30) == 700 + 110 * 30 + 500
    # over 30 kg is an error
    raises_value_error(quote, "B", 30.5)
    raises_value_error(quote, "B", 31)


def test_unknown_zone_rejected():
    raises_value_error(quote, "D", 1)


def test_non_positive_weight_rejected():
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -1)


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 5)]) == (500 + 80) + (1100 + 175 * 5)
    assert quote_many([("B", 30)]) == quote("B", 30)


def test_is_heavy_boundary():
    assert is_heavy(1) is False
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(15.01) is True  # rounds to 16 kg
    assert is_heavy(16) is True
    assert is_heavy(30) is True
    raises_value_error(is_heavy, 30.5)
    raises_value_error(is_heavy, 0)


def test_is_heavy_matches_quote_surcharge():
    for weight in (1, 15, 15.5, 16, 30):
        surcharge = quote("A", weight) - (500 + 80 * int(-(-weight // 1)))
        assert (surcharge == 500) is is_heavy(weight)


def test_quote_many_propagates_errors():
    raises_value_error(quote_many, [("A", 1), ("D", 1)])
    raises_value_error(quote_many, [("B", 31)])
