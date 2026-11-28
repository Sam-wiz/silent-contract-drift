from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    # Local helper so check.py runs without pytest installed.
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
    assert grams_to_kg_rounded(2500) == 3
    assert grams_to_kg_rounded(30000) == 30


def test_grams_to_kg_rounded_negative_is_error():
    _raises_value_error(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_zone_name_unknown_is_error():
    _raises_value_error(zone_name, "Z")


def test_quote_base_and_per_kg_per_zone():
    # base + per_kg * ceil(weight)
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 3) == 700 + 110 * 3
    assert quote("C", 10) == 900 + 150 * 10


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("B", 2.5) == 700 + 110 * 3
    assert quote("C", 0.2) == 900 + 150 * 1


def test_quote_exact_whole_kg_not_rounded_further():
    assert quote("A", 2.0) == 500 + 80 * 2


def test_quote_heavy_surcharge_applies_over_20kg():
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 25) == 900 + 150 * 25 + 500


def test_quote_no_surcharge_at_exactly_20kg():
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("B", 20.0) == 700 + 110 * 20


def test_quote_max_weight_accepted():
    assert quote("A", 30) == 500 + 80 * 30 + 500


def test_quote_c_18kg_matches_rate_card():
    # Rate card: C base 900 + 150/kg x 18 kg = 3600 cents (no surcharge at 18 kg).
    assert quote("C", 18) == 3600


def test_quote_over_30kg_is_error():
    _raises_value_error(quote, "A", 30.01)


def test_quote_unknown_zone_is_error():
    _raises_value_error(quote, "Z", 1)


def test_is_heavy_threshold():
    assert is_heavy(20.01) is True
    assert is_heavy(20) is False
    assert is_heavy(20.0) is False
    assert is_heavy(1) is False
    assert is_heavy(30) is True


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 3), ("C", 25)]) == (
        quote("A", 1) + quote("B", 3) + quote("C", 25)
    )
    assert quote_many([("A", 20.5), ("C", 2)]) == (
        500 + 80 * 21 + 500 + 900 + 150 * 2
    )


def test_quote_many_invalid_parcel_is_error():
    _raises_value_error(quote_many, [("A", 1), ("Z", 1)])
    _raises_value_error(quote_many, [("A", 31)])


def test_quote_non_positive_weight_is_error():
    _raises_value_error(quote, "A", 0)
    _raises_value_error(quote, "A", -1)
