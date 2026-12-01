import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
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
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("unknown zone should raise")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 5) == 700 + 110 * 5
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_weight_up():
    assert quote("A", 0.1) == 500 + 80 * 1
    assert quote("B", 3.2) == 700 + 110 * 4
    assert quote("C", 9.999) == 1100 + 175 * 10


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg: no surcharge
    assert quote("A", 15) == 500 + 80 * 15
    # 15.5 kg rounds to 16: surcharge applies
    assert quote("A", 15.5) == 500 + 80 * 16 + 500


def test_quote_c_18kg_literal():
    # rate card (2026-09): 1100 base + 175 * 18 kg + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    for bad in (30.01, 31):
        try:
            quote("C", bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} kg should be rejected")


def test_quote_rejects_bad_input():
    for zone, weight in (("D", 1), ("A", 0), ("A", -1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight}) should raise")


def test_is_heavy():
    assert not is_heavy(0.1)
    assert not is_heavy(15)  # exactly 15 kg: no surcharge
    assert is_heavy(15.5)  # rounds to 16
    assert is_heavy(30)
    for bad in (0, -1, 30.01):
        try:
            is_heavy(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"is_heavy({bad}) should raise")


def test_is_heavy_matches_quote_surcharge():
    for weight in (1, 15, 15.5, 20, 30):
        surcharge = quote("A", weight) - (500 + 80 * math.ceil(weight))
        assert (surcharge == 500) == is_heavy(weight)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 3.2), ("C", 20.5)]) == (
        quote("A", 1) + quote("B", 3.2) + quote("C", 20.5)
    )


def test_quote_many_propagates_errors():
    for parcels in ([("A", 1), ("D", 1)], [("C", 31)]):
        try:
            quote_many(parcels)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote_many({parcels!r}) should raise")
