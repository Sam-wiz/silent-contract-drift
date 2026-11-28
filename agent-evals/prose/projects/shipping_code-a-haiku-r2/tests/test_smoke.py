import math

from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.rates import HEAVY_OVER_KG, HEAVY_SURCHARGE, MAX_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def raises_value_error(fn, *args):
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
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500.5) == 3
    raises_value_error(grams_to_kg_rounded, -1)
    raises_value_error(grams_to_kg_rounded, float("inf"))


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "Z")


# Expected values are computed from the constants in shipping/rates.py, so the
# tests follow the rate card of record (owned by Finance) instead of a copy of it.


def expected(zone, billable_kg):
    base, per_kg = RATES[zone]
    price = base + per_kg * billable_kg
    if billable_kg > HEAVY_OVER_KG:
        price += HEAVY_SURCHARGE
    return price


def test_quote_base_and_per_kg():
    for zone in RATES:
        assert quote(zone, 1) == expected(zone, 1)
        assert quote(zone, 5) == expected(zone, 5)


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == expected("A", 2)
    assert quote("A", 0.5) == expected("A", 1)
    assert quote("A", 2.0) == expected("A", 2)  # exact whole kg is not bumped


def test_quote_zero_weight_is_base():
    for zone in RATES:
        assert quote(zone, 0) == RATES[zone][0]


def test_quote_heavy_surcharge_threshold():
    # exactly HEAVY_OVER_KG is not over it: no surcharge
    assert quote("A", HEAVY_OVER_KG) == expected("A", HEAVY_OVER_KG)
    assert quote("A", HEAVY_OVER_KG) == RATES["A"][0] + RATES["A"][1] * HEAVY_OVER_KG
    # just over it rounds up past the threshold: surcharge applies
    assert quote("A", HEAVY_OVER_KG + 0.01) == expected("A", HEAVY_OVER_KG + 1)


def test_is_heavy_matches_surcharge():
    # is_heavy must agree with whether quote() adds the surcharge
    for zone in RATES:
        for weight in [0, 1, HEAVY_OVER_KG, HEAVY_OVER_KG + 0.01, MAX_KG]:
            surcharged = quote(zone, weight) - RATES[zone][0] - RATES[zone][1] * math.ceil(weight)
            assert is_heavy(weight) == (surcharged == HEAVY_SURCHARGE)
    assert is_heavy(HEAVY_OVER_KG) is False
    assert is_heavy(HEAVY_OVER_KG + 0.01) is True
    raises_value_error(is_heavy, MAX_KG + 0.01)
    raises_value_error(is_heavy, -1)


def test_quote_c_18kg_literal():
    # Literal from the current rate card: 1100 + 175 * 18 + 500 (heavy surcharge)
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("C", MAX_KG) == expected("C", MAX_KG)
    raises_value_error(quote, "C", MAX_KG + 0.01)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 1), ("C", 1)]) == expected("A", 1) + expected("B", 1) + expected("C", 1)
    assert quote_many(iter([("A", 1.01)])) == quote("A", 1.01)
    raises_value_error(quote_many, [("A", 1), ("Z", 1)])


def test_quote_rejects_unknown_zone_and_bad_weight():
    raises_value_error(quote, "Z", 1)
    raises_value_error(quote, "A", -1)
    raises_value_error(quote, "A", float("nan"))
