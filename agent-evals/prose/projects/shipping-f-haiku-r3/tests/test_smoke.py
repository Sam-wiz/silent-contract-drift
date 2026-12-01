from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("zone_name('D') should raise ValueError")


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 580  # 500 + 80*1
    assert quote("B", 5) == 1250  # 700 + 110*5
    assert quote("C", 1) == 1275  # 1100 + 175*1


def test_quote_rounds_weight_up():
    assert quote("A", 1.2) == 660  # billed as 2 kg: 500 + 80*2
    assert quote("C", 0.5) == 1275  # billed as 1 kg: 1100 + 175*1
    assert quote("B", 4.0) == 1140  # exact kg, no rounding: 700 + 110*4


def test_quote_heavy_surcharge_threshold():
    assert quote("A", 15) == 1700  # exactly 15 kg: no surcharge, 500 + 80*15
    assert quote("A", 15.5) == 2280  # billed as 16 kg: 500 + 80*16 + 500
    assert quote("C", 20) == 5100  # 1100 + 175*20 + 500 surcharge


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(15.5) is True  # billed as 16 kg
    assert is_heavy(30) is True
    for weight in [0, 30.1]:
        try:
            is_heavy(weight)
        except ValueError:
            continue
        raise AssertionError(f"is_heavy({weight!r}) should raise ValueError")


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 5)]) == 580 + 1250
    assert quote_many([("A", 15.5), ("C", 1)]) == 2280 + 1275
    try:
        quote_many([("A", 1), ("D", 1)])
    except ValueError:
        pass
    else:
        raise AssertionError("quote_many with an unknown zone should raise ValueError")


def test_quote_max_weight():
    assert quote("A", 30) == 3400  # 500 + 80*30 + 500 surcharge


def test_quote_rejects_bad_input():
    for zone, weight in [("D", 1), ("A", 30.1), ("A", 0), ("A", -1)]:
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should raise ValueError")
