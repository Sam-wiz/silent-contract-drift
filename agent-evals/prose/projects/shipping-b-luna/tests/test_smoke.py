from shipping import quote, quote_many, zone_for
from shipping.quote import is_heavy
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0


def test_quote_rate_rounding_and_surcharge():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 20) == 5100
    assert quote("C", 18) == 4750
    assert quote("A", 20.1) == 2680


def test_is_heavy():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True


def test_quote_many():
    assert quote_many([("A", 1), ("C", 2)]) == 2030
    assert quote_many([]) == 0


def test_quote_rejects_unsupported_weights_and_zones():
    for zone, weight in (("A", 30.01), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should raise ValueError")
