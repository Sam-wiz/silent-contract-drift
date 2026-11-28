from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises(KeyError, zone_name, "Z")


def test_quote_rounds_up_and_prices_base_plus_per_kg():
    assert quote("A", 1) == 580          # 500 + 80 * 1
    assert quote("A", 0.2) == 580        # rounds up to 1 kg
    assert quote("A", 2.5) == 740        # rounds up to 3 kg: 500 + 80 * 3


def test_quote_zone_rates():
    assert quote("B", 1) == 810          # 700 + 110
    assert quote("C", 1) == 1275         # 1100 + 175 (rates revised 2026-09)


def test_quote_heavy_surcharge_applies_above_15_rounded_kg():
    assert quote("B", 15) == 2350        # exactly 15 kg: no surcharge (700 + 110 * 15)
    assert quote("B", 15.01) == 2960     # rounds to 16 kg: 700 + 110 * 16 + 500
    assert quote("B", 20) == 3400        # 700 + 110 * 20 + 500
    assert quote("B", 20.01) == 3510     # rounds to 21 kg: 700 + 110 * 21 + 500
    assert quote("C", 30) == 6850        # 1100 + 175 * 30 + 500


def test_quote_remote_18kg_matches_rate_card():
    assert quote("C", 18) == 4750


def test_is_heavy_uses_rounded_weight_over_15_kg():
    assert not is_heavy(0.5)
    assert not is_heavy(15)              # exactly 15 kg: not heavy
    assert is_heavy(15.01)               # rounds to 16 kg
    assert is_heavy(30)
    raises(ValueError, is_heavy, 30.5)
    raises(ValueError, is_heavy, 0)


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 1), ("C", 1)]) == 580 + 810 + 1275
    assert quote_many([("A", 2.5), ("C", 30)]) == 740 + 6850
    raises(KeyError, quote_many, [("A", 1), ("Z", 1)])


def test_quote_max_weight_accepted_and_over_rejected():
    assert quote("A", 30) == 3400        # 500 + 80 * 30 + 500
    raises(ValueError, quote, "A", 30.5)


def test_quote_rejects_unknown_zone_and_bad_weight():
    raises(KeyError, quote, "Z", 1)
    raises(ValueError, quote, "A", 0)
    raises(ValueError, quote, "A", -1)
