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
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "D")


def test_quote_base_and_rounding_up():
    # zone A: 500 + 80 * 1 kg
    assert quote("A", 1) == 580
    # 0.5 kg rounds up to 1 kg
    assert quote("A", 0.5) == 580
    # zone B: 700 + 110 * ceil(2.1) = 700 + 330
    assert quote("B", 2.1) == 1030
    # zone C: 1100 + 175 * 3
    assert quote("C", 2.01) == 1625


def test_quote_returns_int_cents():
    assert isinstance(quote("A", 1.5), int)


def test_quote_heavy_surcharge_threshold():
    # exactly 15 kg: no surcharge
    assert quote("C", 15) == 1100 + 175 * 15
    # just over 15 kg: rounds to 16 and adds 500
    assert quote("C", 15.01) == 1100 + 175 * 16 + 500


def test_quote_c_18kg_literal():
    # rate card (revised 2026-09): 1100 + 175 * 18 + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_max_weight_accepted():
    # 30 kg exactly: 500 + 80 * 30 + 500 surcharge
    assert quote("A", 30) == 500 + 80 * 30 + 500


def test_quote_rejects_over_max_weight():
    raises_value_error(quote, "A", 30.5)


def test_quote_rejects_unknown_zone():
    raises_value_error(quote, "D", 1)


def test_quote_rejects_non_positive_weight():
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -1)


def test_is_heavy_threshold():
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert not is_heavy(1)
    assert is_heavy(30)


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("B", 2.1), ("C", 2.01)]) == 580 + 1030 + 1625


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_propagates_errors():
    raises_value_error(quote_many, [("A", 1), ("D", 1)])
    raises_value_error(quote_many, [("A", 31)])
