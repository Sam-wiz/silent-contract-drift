import math

from shipping import quote, zone_for, zone_name
from shipping.quote import is_heavy, quote_many
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded_up():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(999) == 1
    assert grams_to_kg_rounded(1000) == 1  # exact kg is not bumped
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20001) == 21


def test_grams_to_kg_rounded_float_input():
    assert grams_to_kg_rounded(1000.0) == 1
    assert grams_to_kg_rounded(1000.5) == 2
    assert isinstance(grams_to_kg_rounded(1500.0), int)


def test_grams_to_kg_rounded_rejects_negative():
    try:
        grams_to_kg_rounded(-1)
    except ValueError:
        return
    raise AssertionError("expected ValueError for negative grams")


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_zone_name_rejects_unknown_zone():
    try:
        zone_name("D")
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown zone")


def test_rate_table_matches_rate_card():
    # docs/RATES.md (revised 2026-09): A 500/80, B 700/110, C 1100/175;
    # surcharge 500 over 15 kg; max 30 kg.
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert HEAVY_THRESHOLD_KG == 15
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {args!r}")


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 500 + 80 * 1  # 0.5 kg -> 1 kg
    assert quote("A", 1.0) == 500 + 80 * 1  # exact kg is not bumped
    assert quote("A", 1.01) == 500 + 80 * 2  # just over 1 kg -> 2 kg
    assert quote("B", 2.5) == 700 + 110 * 3


def test_quote_each_zone():
    assert quote("A", 3) == 500 + 80 * 3 == 740
    assert quote("B", 3) == 700 + 110 * 3 == 1030
    assert quote("C", 3) == 1100 + 175 * 3 == 1625


def test_quote_no_surcharge_at_exactly_15kg():
    assert quote("C", 15) == 1100 + 175 * 15 == 3725


def test_quote_surcharge_just_over_15kg():
    # 15.5 kg bills as 16 kg and crosses the threshold.
    assert quote("C", 15.5) == 1100 + 175 * 16 + 500 == 4400


def test_quote_surcharge_applies_in_middle_range():
    assert quote("B", 25) == 700 + 110 * 25 + 500 == 3950


def test_quote_accepts_exactly_30kg():
    assert quote("A", 30) == 500 + 80 * 30 + 500 == 3400


def test_quote_returns_int_cents():
    assert isinstance(quote("A", 2.2), int)


def test_quote_rejects_over_30kg():
    _raises(quote, "A", 30.5)
    _raises(quote, "C", 31)


def test_quote_rejects_unknown_zone():
    _raises(quote, "D", 1)


def test_quote_rejects_non_positive_weight():
    _raises(quote, "A", 0)
    _raises(quote, "A", -1)


def test_pricing_examples_12kg_and_18kg():
    # Values in docs/pricing-examples.md.
    assert quote("A", 12) == 1460
    assert quote("B", 12) == 2020
    assert quote("C", 12) == 3200
    assert quote("A", 18) == 2440
    assert quote("B", 18) == 3180
    assert quote("C", 18) == 4750


def test_quote_c_18kg_matches_rate_card_literal():
    # docs/RATES.md (revised 2026-09): 1100 base + 175 x 18 kg + 500 heavy surcharge.
    assert quote("C", 18) == 4750


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_sums_parcels():
    # A 1 kg = 580, B 3 kg = 1030, C 15.5 kg (16 billed + surcharge) = 4400.
    assert quote_many([("A", 1), ("B", 3), ("C", 15.5)]) == 580 + 1030 + 4400


def test_quote_many_surcharge_is_per_parcel():
    # Each parcel over 15 kg gets its own 500-cent surcharge.
    assert quote_many([("A", 25), ("A", 25)]) == 2 * (500 + 80 * 25 + 500) == 6000


def test_quote_many_accepts_any_iterable():
    assert quote_many(p for p in [("C", 3)]) == 1625


def test_quote_many_propagates_invalid_parcel():
    _raises(quote_many, [("A", 1), ("A", 31)])
    _raises(quote_many, [("D", 1)])


def test_is_heavy_threshold():
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True  # max accepted weight is still heavy
    assert is_heavy(0.5) is False


def test_is_heavy_agrees_with_quote_surcharge():
    # is_heavy must match whether quote adds the 500-cent surcharge.
    for w in [1, 14.9, 15, 15.5, 20, 30]:
        base_only = RATES["C"][0] + RATES["C"][1] * math.ceil(w)
        assert (quote("C", w) - base_only == HEAVY_SURCHARGE_CENTS) == is_heavy(w), w


def test_is_heavy_rejects_unpriced_weights():
    _raises(is_heavy, 0)
    _raises(is_heavy, 30.5)
