import math

from shipping import rates, zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_names():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2300) == 3


def test_quote_base_and_rounding_up():
    assert quote("A", 1) == 500 + 80
    assert quote("A", 0.5) == 500 + 80  # rounds up to 1 kg
    assert quote("B", 2.3) == 700 + 110 * 3  # rounds up to 3 kg
    base_c, per_kg_c = rates.RATES["C"]
    assert quote("C", 0) == base_c  # zero weight bills base only


def test_quote_heavy_surcharge_boundary():
    base_c, per_kg_c = rates.RATES["C"]
    at = rates.HEAVY_OVER_KG
    assert quote("C", at) == base_c + per_kg_c * at  # at threshold: no surcharge
    assert quote("C", at + 0.5) == base_c + per_kg_c * (at + 1) + rates.HEAVY_SURCHARGE  # over: surcharge


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises_value_error(quote, "A", 30.1)


def test_is_heavy_matches_surcharge():
    at = rates.HEAVY_OVER_KG
    assert not is_heavy(at)  # at threshold: not heavy
    assert is_heavy(at + 0.5)  # rounds up past threshold: heavy
    assert not is_heavy(0.5)
    assert is_heavy(rates.MAX_KG)
    _raises_value_error(is_heavy, rates.MAX_KG + 0.5)
    _raises_value_error(is_heavy, -1)
    # quote adds the surcharge exactly when is_heavy is True
    for w in (1, at, at + 0.5, rates.MAX_KG):
        base, per_kg = rates.RATES["B"]
        expected = base + per_kg * math.ceil(w) + (rates.HEAVY_SURCHARGE if is_heavy(w) else 0)
        assert quote("B", w) == expected


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750  # 1100 + 175 * 18 + 500 heavy surcharge


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2.3), ("C", 20.5)]) == (
        quote("A", 1) + quote("B", 2.3) + quote("C", 20.5)
    )
    _raises_value_error(quote_many, [("A", 1), ("A", 30.1)])


def test_quote_rejects_unknown_zone_and_negative_weight():
    _raises_value_error(quote, "Z", 1)
    _raises_value_error(quote, "A", -1)
