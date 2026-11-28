from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


class raises:
    """Minimal stand-in for pytest.raises so check.py runs without pytest."""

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
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    with raises(ValueError):
        grams_to_kg_rounded(-1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    with raises(ValueError):
        zone_name("Z")


def test_quote_base_and_rounding_up():
    # Zone A: base 500 + 80/kg.
    assert quote("A", 1) == 580
    assert quote("A", 0.01) == 580  # rounds up to 1 kg
    assert quote("A", 1.5) == 660  # rounds up to 2 kg
    assert quote("A", 2) == 660  # exact whole kg is not rounded further


def test_quote_c_18kg_literal():
    # Rate card: 1100 + 175 * 18 + 500 heavy surcharge (over 15 kg) = 4750.
    assert quote("C", 18) == 4750


def test_quote_each_zone():
    assert quote("B", 3) == 700 + 110 * 3
    assert quote("C", 3) == 1100 + 175 * 3


def test_heavy_surcharge_boundary():
    # Exactly 15 kg is not "over 15 kg": no surcharge.
    assert quote("A", 15) == 500 + 80 * 15
    # Just over 15 kg rounds to 16 kg and adds 500 cents.
    assert quote("A", 15.5) == 500 + 80 * 16 + 500


def test_is_heavy():
    assert not is_heavy(0.5)
    assert not is_heavy(15)  # exactly 15 kg is not over the threshold
    assert is_heavy(15.01)  # raw weight, so 15.01 counts even though it rounds to 16
    assert is_heavy(30)
    # is_heavy agrees with whether quote() adds the surcharge.
    assert quote("A", 15.01) - (500 + 80 * 16) == 500
    assert quote("A", 15) - (500 + 80 * 15) == 0


def test_max_weight_accepted_and_over_rejected():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    with raises(ValueError):
        quote("A", 30.01)


def test_quote_many():
    # 580 (A, 1 kg) + 1030 (B, 3 kg) + 5100 (C, 20 kg, heavy: 1100 + 3500 + 500)
    assert quote_many([("A", 1), ("B", 3), ("C", 20)]) == 580 + 1030 + 5100
    assert quote_many([]) == 0
    assert quote_many(iter([("A", 1)])) == 580
    with raises(ValueError):
        quote_many([("A", 1), ("Z", 1)])


def test_unknown_zone_and_nonpositive_weight_rejected():
    with raises(ValueError):
        quote("Z", 1)
    with raises(ValueError):
        quote("A", 0)
    with raises(ValueError):
        quote("A", -1)
