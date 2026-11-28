import math

from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.rates import RATES
from shipping.utils import fmt, grams_to_kg_rounded


class raises:
    """Minimal stand-in for pytest.raises so check.py needs no pytest."""

    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, etype, value, tb):
        if etype is None:
            raise AssertionError(f"expected {self.exc.__name__}")
        return issubclass(etype, self.exc)


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(3000) == 3
    assert grams_to_kg_rounded(3001) == 4
    assert grams_to_kg_rounded(20500) == 21
    with raises(ValueError):
        grams_to_kg_rounded(-1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    with raises(ValueError):
        zone_name("Z")


def test_rate_card_matches_docs():
    # docs/RATES.md (revised 2026-09): A 500/80, B 700/110, C 1100/175
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}


def test_quote_base_and_rounding():
    # base + per_kg * ceil(weight)
    assert quote("A", 1) == 580
    assert quote("A", 0.5) == 580          # rounds up to 1 kg
    assert quote("A", 2.0) == 660          # exact whole kg, no extra kg
    assert quote("A", 2.01) == 740         # rounds up to 3 kg
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1275
    assert quote("C", 3.2) == 1100 + 175 * 4


def test_quote_returns_int_cents():
    assert isinstance(quote("B", 4.5), int)


def test_is_heavy():
    assert is_heavy(15) is False      # exactly 15 kg: no surcharge
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    assert is_heavy(1) is False
    with raises(ValueError):
        is_heavy(0)
    with raises(ValueError):
        is_heavy(30.01)


def test_is_heavy_matches_surcharge():
    # The surcharge in quote() should be exactly the is_heavy() decision.
    for w in (1, 15, 15.01, 25, 30):
        base_only = 1100 + 175 * math.ceil(w)
        expected = base_only + (500 if is_heavy(w) else 0)
        assert quote("C", w) == expected


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # 580 (A, 1 kg) + 1275 (C, 1 kg) + 1100+175*21+500 (C, 20.5 kg)
    assert quote_many([("A", 1), ("C", 1), ("C", 20.5)]) == 580 + 1275 + 5275
    assert quote_many(iter([("B", 1), ("B", 2)])) == 810 + 920
    with raises(ValueError):
        quote_many([("A", 1), ("Z", 1)])


def test_heavy_surcharge_boundary():
    # Exactly 15 kg is not "over 15": no surcharge.
    assert quote("C", 15) == 1100 + 175 * 15
    # 15.5 kg bills as 16 kg and is over 15: surcharge applies.
    assert quote("C", 15.5) == 1100 + 175 * 16 + 500
    assert quote("A", 20.01) == 500 + 80 * 21 + 500


def test_quote_c_18kg_literal():
    # docs/RATES.md (revised 2026-09): zone C, 18 kg is over 15 kg, so it
    # takes the 500-cent surcharge. Literal value, not computed.
    assert quote("C", 18) == 4750


def test_max_weight_accepted_and_over_rejected():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    with raises(ValueError):
        quote("A", 30.01)


def test_unknown_zone_rejected():
    with raises(ValueError):
        quote("Z", 1)


def test_nonpositive_weight_rejected():
    with raises(ValueError):
        quote("A", 0)
    with raises(ValueError):
        quote("A", -1)
