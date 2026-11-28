from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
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
        raise AssertionError("expected ValueError for negative grams")


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for unknown zone 'D'")


def test_quote_base_and_rounding():
    # Zone A: base 500, 80 per kg. Weight rounds up to the next whole kg.
    assert quote("A", 0.5) == 580
    assert quote("A", 1.0) == 580
    assert quote("A", 1.01) == 660
    # Zone B: base 700, 110 per kg.
    assert quote("B", 3.0) == 1030
    # Zone C (revised 2026-09): base 1100, 175 per kg. 10.2 kg rounds to 11.
    assert quote("C", 10.2) == 1100 + 175 * 11


def test_quote_heavy_surcharge_boundary():
    # Heavy threshold is 15 kg (revised 2026-09). Exactly 15 kg: no surcharge.
    assert quote("A", 15.0) == 500 + 80 * 15
    # 15.5 kg rounds to 16 kg, which is over 15: surcharge applies.
    assert quote("A", 15.5) == 500 + 80 * 16 + 500


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(15.0) is False  # exactly the threshold: not over
    assert is_heavy(15.01) is True  # rounds to 16 kg
    assert is_heavy(30.0) is True
    for bad in (0, 30.5):
        try:
            is_heavy(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad} kg")


def test_quote_c_18kg_literal():
    # Literal from the rate card: 1100 base + 175 x 18 kg + 500 heavy surcharge.
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("A", 30.0) == 500 + 80 * 30 + 500
    for bad in (30.5, 31):
        try:
            quote("A", bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad} kg")


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1.0)]) == 580
    # 580 + 1030 + 3025 = 4635
    assert quote_many([("A", 1.0), ("B", 3.0), ("C", 10.2)]) == 4635
    try:
        quote_many([("A", 1.0), ("D", 1.0)])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for unknown zone in list")


def test_quote_rejects_bad_input():
    for zone, weight in (("D", 1), ("A", 0), ("A", -1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {zone!r}, {weight!r}")
