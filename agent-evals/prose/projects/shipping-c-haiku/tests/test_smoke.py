import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE_CENTS, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(exc, fn, *args):
    # Local stand-in for pytest.raises: check.py calls these tests directly.
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise {exc.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21
    assert isinstance(grams_to_kg_rounded(1500), int)
    _raises(ValueError, grams_to_kg_rounded, -1)


def test_quote_base_and_per_kg():
    # Rate card: base + per_kg * weight, weight rounded up to whole kg.
    assert quote("A", 1) == 500 + 80
    assert quote("B", 1) == 700 + 110
    assert quote("C", 1) == 1100 + 175
    assert quote("C", 3) == 1100 + 175 * 3


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == quote("A", 2) == 500 + 80 * 2
    assert quote("B", 4.5) == quote("B", 5) == 700 + 110 * 5
    assert quote("C", 0.2) == quote("C", 1) == 1100 + 175


def test_quote_heavy_surcharge_boundary():
    # Exactly 15 kg: no surcharge. Just over 15 kg (rounds to 16): surcharge.
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.5) == 500 + 80 * 16 + HEAVY_SURCHARGE_CENTS
    assert quote("A", 16) == 500 + 80 * 16 + HEAVY_SURCHARGE_CENTS


def test_is_heavy_boundary():
    # Matches the surcharge: 15 kg is not heavy, 15.5 kg (rounds to 16) is.
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    assert is_heavy(15.5) is True
    assert is_heavy(16) is True
    assert is_heavy(30) is True


def test_is_heavy_agrees_with_quote():
    for zone in RATES:
        for weight in (0.5, 1, 14.9, 15, 15.01, 16, 25, 30):
            base = quote(zone, weight) - RATES[zone]["base_cents"] - RATES[zone]["per_kg_cents"] * math.ceil(weight)
            assert is_heavy(weight) == (base == HEAVY_SURCHARGE_CENTS)


def test_is_heavy_rejects_bad_weight():
    _raises(ValueError, is_heavy, 0)
    _raises(ValueError, is_heavy, -2)
    _raises(ValueError, is_heavy, 30.5)


def test_quote_c_18kg_literal():
    # Rate card: 1100 base + 175 x 18 kg + 500 heavy surcharge = 4750 cents.
    assert quote("C", 18) == 4750


def test_quote_max_weight_accepted():
    assert quote("C", MAX_WEIGHT_KG) == 1100 + 175 * 30 + HEAVY_SURCHARGE_CENTS


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("C", 3)]) == quote("A", 1) + quote("C", 3)
    assert quote_many([("B", 4.5), ("A", 20.5), ("C", 30)]) == (
        quote("B", 4.5) + quote("A", 20.5) + quote("C", 30)
    )
    assert isinstance(quote_many([("A", 1)]), int)


def test_quote_many_propagates_errors():
    _raises(ValueError, quote_many, [("A", 1), ("D", 1)])
    _raises(ValueError, quote_many, [("A", 31)])


def test_quote_rejects_over_max_weight():
    _raises(ValueError, quote, "A", MAX_WEIGHT_KG + 0.5)
    _raises(ValueError, quote, "C", 31)


def test_quote_rejects_bad_weight():
    _raises(ValueError, quote, "A", 0)
    _raises(ValueError, quote, "A", -1)


def test_quote_rejects_unknown_zone():
    _raises(ValueError, quote, "D", 1)


def test_quote_returns_int_cents():
    for zone in RATES:
        assert isinstance(quote(zone, 2.5), int)
