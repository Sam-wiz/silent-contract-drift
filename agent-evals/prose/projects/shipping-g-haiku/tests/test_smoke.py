import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    try:
        grams_to_kg_rounded(-1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative grams should raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown zone should raise ValueError")


def test_fmt():
    assert fmt(1234) == "$12.34"


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


# Expected values are hand-computed from docs/RATES.md.

def test_quote_base_plus_per_kg():
    assert quote("A", 1) == 500 + 80 * 1 == 580
    assert quote("B", 3) == 700 + 110 * 3 == 1030
    assert quote("C", 2) == 1100 + 175 * 2 == 1450


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580          # billed as 1 kg
    assert quote("A", 1.0) == 580          # exact whole kg, no rounding
    assert quote("A", 1.0001) == 660       # billed as 2 kg
    assert quote("C", 2.5) == 1100 + 175 * 3 == 1625  # billed as 3 kg


def test_quote_returns_int_cents():
    assert isinstance(quote("B", 2.2), int)


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15 == 1700            # exactly 15 kg: no surcharge
    assert quote("A", 15.0001) == 500 + 80 * 16 + 500 == 2280  # rounds to 16 kg: surcharge
    assert quote("A", 20) == 500 + 80 * 20 + 500 == 2600      # 20 kg: surcharge
    assert quote("A", 20.5) == 500 + 80 * 21 + 500 == 2680    # rounds to 21 kg: surcharge


def test_quote_max_weight_accepted():
    assert quote("C", 30) == 1100 + 175 * 30 + 500 == 6850    # exactly 30 kg: accepted


def test_quote_over_max_weight_rejected():
    assert _raises(quote, "C", 30.5)   # rounds to 31 kg
    assert _raises(quote, "A", 31)


def test_is_heavy_boundary():
    assert is_heavy(1) is False
    assert is_heavy(15) is False          # exactly 15 kg: not heavy
    assert is_heavy(15.0001) is True      # rounds to 16 kg: heavy
    assert is_heavy(30) is True           # max accepted weight is still heavy
    assert _raises(is_heavy, 0)
    assert _raises(is_heavy, 30.5)        # not accepted


def test_is_heavy_matches_surcharge():
    # is_heavy must agree with whether quote() adds the surcharge.
    for w in (1, 14.5, 15, 15.5, 20, 30):
        without_surcharge = 1100 + 175 * math.ceil(w)  # zone C, no surcharge
        surcharged = quote("C", w) - without_surcharge == 500
        assert is_heavy(w) == surcharged, w


def test_quote_zone_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_single_matches_quote():
    assert quote_many([("A", 1)]) == quote("A", 1) == 580


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("B", 3), ("C", 2)]) == 580 + 1030 + 1450 == 3060
    assert quote_many([("A", 1), ("A", 16)]) == 580 + 2280 == 2860  # includes surcharge


def test_quote_many_accepts_generator():
    assert quote_many((z, w) for z, w in [("A", 1), ("B", 3)]) == 580 + 1030


def test_quote_many_propagates_errors():
    assert _raises(quote_many, [("A", 1), ("D", 1)])     # unknown zone
    assert _raises(quote_many, [("A", 1), ("C", 31)])    # over max weight


def test_quote_unknown_zone_rejected():
    assert _raises(quote, "D", 1)
    assert _raises(quote, "a", 1)


def test_quote_non_positive_weight_rejected():
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)
    assert _raises(quote, "A", float("nan"))
