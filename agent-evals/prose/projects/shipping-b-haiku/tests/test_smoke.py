from shipping import quote, zone_for, zone_name
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    assert isinstance(grams_to_kg_rounded(2500), int)
    assert _raises(grams_to_kg_rounded, -1)
    assert _raises(grams_to_kg_rounded, float("nan"))


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_base_and_per_kg():
    # base + per_kg * billed kg, per docs/RATES.md
    assert quote("A", 1) == 500 + 80 * 1 == 580
    assert quote("B", 3) == 700 + 110 * 3 == 1030
    assert quote("C", 10) == 900 + 150 * 10 == 2400


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == quote("A", 1) == 580
    assert quote("A", 2.0) == 660
    assert quote("A", 2.01) == quote("A", 3) == 740


def test_quote_returns_int_cents():
    assert isinstance(quote("B", 4.2), int)


def test_quote_heavy_surcharge_threshold_is_strict():
    # Exactly 20 kg is not "over 20 kg": no surcharge.
    assert quote("A", 20) == 500 + 80 * 20 == 2100
    # Just over 20 kg rounds to 21 and adds 500 cents.
    assert quote("A", 20.01) == 500 + 80 * 21 + 500 == 2680


def test_quote_heavy_surcharge_applies():
    assert quote("B", 25) == 700 + 110 * 25 + 500 == 3950


def test_quote_max_weight_accepted():
    # Exactly 30 kg is not "over 30 kg": accepted.
    assert quote("C", 30) == 900 + 150 * 30 + 500 == 5900


def test_quote_rejects_over_max_weight():
    assert _raises(quote, "C", 30.01)
    assert _raises(quote, "A", 31)


def test_quote_rejects_non_positive_and_nan():
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)
    assert _raises(quote, "A", float("nan"))


def test_quote_rejects_unknown_zone():
    assert _raises(quote, "D", 1)


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(20) is False   # not over 20 kg
    assert is_heavy(20.01) is True
    assert is_heavy(30) is True    # still accepted
    assert _raises(is_heavy, 30.01)
    assert _raises(is_heavy, 0)
    assert _raises(is_heavy, float("nan"))


def test_is_heavy_matches_quote_surcharge():
    # Same parcel, with and without surcharge: the difference is exactly 500.
    for w in (19.5, 20, 20.01, 25, 30):
        base_price = quote("B", w) - (500 if is_heavy(w) else 0)
        assert base_price == quote("B", w) - (500 if w > 20 else 0)


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # 580 + 1030 + 2400 = 4010
    assert quote_many([("A", 1), ("B", 3), ("C", 10)]) == 4010
    # Per-parcel pricing: the heavy surcharge applies to the 25 kg parcel only.
    assert quote_many([("A", 20.01), ("B", 25)]) == 2680 + 3950


def test_quote_many_rejects_invalid_parcel():
    assert _raises(quote_many, [("A", 1), ("D", 1)])
    assert _raises(quote_many, [("C", 31)])


def test_quote_c_18kg_rate_card():
    assert quote("C", 18) == 3600
