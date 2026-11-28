import math

from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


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
    assert grams_to_kg_rounded(20500) == 21
    try:
        grams_to_kg_rounded(-1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative grams should raise ValueError")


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


def test_rates_match_rate_card():
    # docs/RATES.md: A 500/80, B 700/110, C 900/150; surcharge 500; max 30 kg
    assert RATES == {
        "A": {"base": 500, "per_kg": 80},
        "B": {"base": 700, "per_kg": 110},
        "C": {"base": 900, "per_kg": 150},
    }
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_basic_and_rounding_up():
    assert quote("A", 1) == 580          # 500 + 80*1
    assert quote("B", 1) == 810          # 700 + 110*1
    assert quote("C", 1) == 1050         # 900 + 150*1
    assert quote("A", 0.5) == 580        # rounds up to 1 kg
    assert quote("A", 2.01) == 740       # rounds up to 3 kg: 500 + 240
    assert quote("C", 4.2) == 900 + 150 * 5


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 20) == 500 + 80 * 20          # exactly 20 kg: no surcharge
    assert quote("A", 20.5) == 500 + 80 * 21 + 500  # over 20 kg: surcharge
    assert quote("B", 25) == 700 + 110 * 25 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 900 + 150 * 30 + 500
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("30.01 kg should be rejected")


def test_quote_rejects_bad_input():
    for zone, weight in [("D", 1), ("A", 0), ("A", -1), ("A", float("nan"))]:
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should raise ValueError")


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(20) is False      # exactly 20 kg: no surcharge
    assert is_heavy(20.01) is True
    assert is_heavy(30) is True
    # consistent with quote(): the surcharge is exactly the is_heavy difference
    assert quote("A", 20.01) == 500 + 80 * 21 + HEAVY_SURCHARGE_CENTS  # 20.01 rounds to 21 kg
    assert quote("A", 25) == 500 + 80 * 25 + HEAVY_SURCHARGE_CENTS
    assert quote("A", 19) == 500 + 80 * 19


def test_quote_c_18kg_literal():
    # docs/RATES.md: zone C base 900 + 150 per kg * 18 kg = 3600 cents
    assert quote("C", 18) == 3600


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1) == 580
    # 580 + 810 + (500 + 80*21 + 500) = 580 + 810 + 2180
    assert quote_many([("A", 1), ("B", 1), ("A", 20.5)]) == 580 + 810 + 2680
    # surcharge applies per parcel, not once per shipment
    assert quote_many([("A", 25), ("A", 25)]) == 2 * quote("A", 25)
    try:
        quote_many([("A", 1), ("A", 30.5)])
    except ValueError:
        pass
    else:
        raise AssertionError("an over-limit parcel should raise ValueError")


def test_quote_returns_int_cents():
    value = quote("B", 3.3)
    assert isinstance(value, int)
    assert value == 700 + 110 * math.ceil(3.3)
