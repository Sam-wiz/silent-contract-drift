from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _assert_raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__} from {fn.__name__}{args}")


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


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _assert_raises(ValueError, zone_name, "Z")


def test_quote_basic_each_zone():
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 1) == 700 + 110 * 1
    assert quote("C", 1) == 1100 + 175 * 1


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("B", 3.2) == 700 + 110 * 4
    assert quote("C", 0.5) == 1100 + 175 * 1


def test_quote_exact_whole_kg_not_rounded_further():
    assert quote("A", 5) == 500 + 80 * 5


def test_quote_no_surcharge_at_15kg():
    assert quote("A", 15) == 500 + 80 * 15


def test_quote_no_surcharge_when_only_rounding_reaches_15kg():
    # 14.5 kg bills as 15 kg, but the surcharge applies to the actual weight (over 15).
    assert quote("A", 14.5) == 500 + 80 * 15


def test_quote_surcharge_over_15kg():
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("C", 16) == 1100 + 175 * 16 + 500


def test_is_heavy_boundary():
    assert not is_heavy(15)
    assert not is_heavy(14.5)
    assert is_heavy(15.01)
    assert is_heavy(16)


def test_is_heavy_matches_quote_surcharge():
    for weight in (1, 14.5, 15, 15.5, 16, 30):
        surcharge_applied = quote("A", weight) - (500 + 80 * int(-(-weight // 1)))
        assert (surcharge_applied == 500) == is_heavy(weight)


def test_quote_c_18kg_matches_rate_card():
    assert quote("C", 18) == 4750


def test_quote_max_weight_accepted():
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_over_30kg_is_error():
    _assert_raises(ValueError, quote, "A", 30.5)
    _assert_raises(ValueError, quote, "C", 31)


def test_quote_non_positive_weight_is_error():
    _assert_raises(ValueError, quote, "A", 0)
    _assert_raises(ValueError, quote, "A", -1)


def test_quote_unknown_zone_is_error():
    _assert_raises(ValueError, quote, "Z", 1)


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_sums_each_parcel():
    parcels = [("A", 1), ("B", 3.2), ("C", 16)]
    expected = quote("A", 1) + quote("B", 3.2) + quote("C", 16)
    assert quote_many(parcels) == expected
    assert quote_many(parcels) == 580 + 1140 + (1100 + 175 * 16 + 500)


def test_quote_many_propagates_parcel_errors():
    _assert_raises(ValueError, quote_many, [("A", 1), ("C", 31)])
