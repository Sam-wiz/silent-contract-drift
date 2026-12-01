import math

from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.rates import RATES
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError from {fn.__name__}{args}")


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
    _raises_value_error(zone_name, "Z")


def test_rates_match_rate_card():
    # docs/RATES.md: A 500/80, B 700/110, C 900/150
    assert RATES == {
        "A": {"base": 500, "per_kg": 80},
        "B": {"base": 700, "per_kg": 110},
        "C": {"base": 900, "per_kg": 150},
    }


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1050


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580          # rounds to 1 kg
    assert quote("A", 2.1) == 500 + 80 * 3  # rounds to 3 kg
    assert quote("C", 4.0) == 900 + 150 * 4  # exact kg stays put


def test_quote_heavy_surcharge_boundary():
    assert quote("C", 20) == 900 + 150 * 20         # not over 20 kg: no surcharge
    assert quote("C", 20.5) == 900 + 150 * 21 + 500  # over 20 kg: surcharge
    assert quote("A", 25) == 500 + 80 * 25 + 500


def test_quote_max_weight_accepted():
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_over_max_weight_raises():
    _raises_value_error(quote, "A", 30.5)


def test_is_heavy_boundary():
    assert not is_heavy(1)
    assert not is_heavy(20)      # not over 20 kg
    assert is_heavy(20.5)        # rounds to 21 kg
    assert is_heavy(30)


def test_is_heavy_matches_surcharge():
    for w in (1, 19.9, 20, 20.01, 25, 30):
        base_and_kg = quote("A", w) - (500 + 80 * math.ceil(w))
        assert (base_and_kg == 500) == is_heavy(w), w


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 3600


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    assert quote_many([("A", 1), ("B", 1), ("C", 20.5)]) == 580 + 810 + (900 + 150 * 21 + 500)
    assert quote_many(iter([("A", 2.1)])) == quote("A", 2.1)


def test_quote_many_propagates_errors():
    _raises_value_error(quote_many, [("A", 1), ("Z", 1)])
    _raises_value_error(quote_many, [("A", 30.5)])


def test_quote_unknown_zone_raises():
    _raises_value_error(quote, "Z", 1)


def test_quote_nonpositive_weight_raises():
    _raises_value_error(quote, "A", 0)
