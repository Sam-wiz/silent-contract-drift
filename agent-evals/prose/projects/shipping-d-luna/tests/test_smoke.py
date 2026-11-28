from shipping import quote, quote_many, zone_for, zone_name
from shipping.quote import is_heavy
from shipping.utils import fmt, grams_to_kg_rounded


def assert_raises(error_type, func, *args):
    try:
        func(*args)
    except error_type:
        return
    raise AssertionError(f"expected {error_type.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2


def test_quote_rounds_weight_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2.5) == 1625


def test_quote_zone_c_18_kg_exact_rate_card_amount():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_only_over_15_kg():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_accepts_30_kg_and_rejects_more():
    assert quote("C", 30) == 6850
    assert_raises(ValueError, quote, "C", 30.01)


def test_quote_rejects_unknown_zone_and_negative_weight():
    assert_raises(ValueError, quote, "D", 1)
    assert_raises(ValueError, quote, "A", -1)


def test_quote_many_sums_rate_card_quotes():
    assert quote_many([("A", 1), ("C", 16)]) == 580 + 1100 + 175 * 16 + 500
    assert quote_many([]) == 0
