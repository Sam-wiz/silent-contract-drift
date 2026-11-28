from shipping import zone_for
from shipping import quote, quote_many
from shipping.quote import is_heavy
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2


def test_quote_rates_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100
    assert quote("C", 18) == 4750


def test_quote_surcharge_boundary():
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_weight_limit_and_invalid_zone():
    assert quote("C", 30) == 6850
    for zone, weight in (("A", 30.01), ("A", -0.1), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid quote inputs must raise ValueError")


def test_quote_many():
    assert quote_many([("A", 1), ("C", 16)]) == 580 + 4400
    assert quote_many([]) == 0
