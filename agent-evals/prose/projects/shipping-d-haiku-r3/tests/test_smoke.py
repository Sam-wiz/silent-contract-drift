from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.rates import RATES
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("Z")
    except ValueError:
        pass
    else:
        raise AssertionError("zone_name('Z') should raise ValueError")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2300) == 3


def test_rates_match_card():
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}


def test_quote_base_per_zone():
    # base + per_kg * 1
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1275


def test_pricing_examples():
    # matches docs/pricing-examples.md
    assert [quote(z, 12) for z in "ABC"] == [1460, 2020, 3200]
    assert [quote(z, 18) for z in "ABC"] == [2440, 3180, 4750]


def test_quote_c_18kg_literal():
    # rate card: 1100 base + 175 * 18 kg + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_rounds_weight_up():
    assert quote("A", 0.2) == 580          # ceil -> 1 kg
    assert quote("A", 2.3) == 500 + 80 * 3  # ceil -> 3 kg == 740
    assert quote("B", 2.0) == 700 + 110 * 2  # exact kg, no extra rounding


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15          # exactly 15 kg: no surcharge
    assert quote("A", 15.5) == 500 + 80 * 16 + 500  # over 15 kg: surcharge


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500  # 30 kg accepted


def test_is_heavy():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
    assert is_heavy(1) is False
    assert is_heavy(30) is True
    # agrees with quote(): heavy parcels pay the surcharge, others don't
    assert is_heavy(15.5) and quote("A", 15.5) == 500 + 80 * 16 + 500
    assert not is_heavy(15) and quote("A", 15) == 500 + 80 * 15


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1) == 580
    # 580 + 740 + 6850
    assert quote_many([("A", 1), ("A", 2.3), ("C", 30)]) == 580 + 740 + 6850


def test_quote_rejects_bad_input():
    for zone, kg in [("Z", 1), ("A", 0), ("A", -1), ("A", 30.5)]:
        try:
            quote(zone, kg)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {kg!r}) should raise ValueError")
