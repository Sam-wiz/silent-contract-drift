import math

from shipping import quote, zone_for, zone_name
from shipping.quote import is_heavy, quote_many
from shipping.rates import HEAVY_SURCHARGE_CENTS, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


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
    assert raises_value_error(zone_name, "D")


# Rate card (docs/RATES.md, revised 2026-09): base + per_kg * ceil(weight), +500 over 15 kg, reject over 30 kg.

def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 3) == 700 + 110 * 3
    assert quote("C", 5) == 1100 + 175 * 5


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == quote("A", 2) == 500 + 80 * 2
    assert quote("C", 0.5) == quote("C", 1) == 1100 + 175


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15          # exactly 15 kg: no surcharge
    assert quote("A", 15.5) == 500 + 80 * 16 + 500  # rounds to 16 kg: surcharge
    assert quote("B", 16) == 700 + 110 * 16 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    assert raises_value_error(quote, "C", 30.01)


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750  # 1100 base + 175 * 18 kg + 500 heavy surcharge


def test_quote_rejects_bad_input():
    assert raises_value_error(quote, "D", 1)
    assert raises_value_error(quote, "A", 0)
    assert raises_value_error(quote, "A", -1)


def test_quote_returns_int_cents():
    assert isinstance(quote("A", 2.5), int)


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(15) is False     # exactly 15 kg: not heavy
    assert is_heavy(15.01) is True   # rounds to 16 kg: heavy
    assert is_heavy(30) is True
    assert raises_value_error(is_heavy, 30.01)
    assert raises_value_error(is_heavy, 0)


def test_is_heavy_matches_quote_surcharge():
    for zone, (base, per_kg) in RATES.items():
        for w in (1, 15, 15.5, 20, 30):
            billed = math.ceil(w)
            expected = base + per_kg * billed + (HEAVY_SURCHARGE_CENTS if is_heavy(w) else 0)
            assert quote(zone, w) == expected


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("C", 5), ("B", 15.5)]) == (
        quote("A", 1) + quote("C", 5) + quote("B", 15.5)
    )
    assert raises_value_error(quote_many, [("A", 1), ("D", 1)])
