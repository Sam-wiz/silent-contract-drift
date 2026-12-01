from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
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
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2


def test_quote():
    for zone, weight, expected in [
        ("A", 0, 500),
        ("A", 1, 580),
        ("B", 1.01, 920),
        ("C", 20, 5100),
        ("C", 20.01, 5275),
        ("B", 30, 4500),
    ]:
        assert quote(zone, weight) == expected


def test_quote_zone_c_18kg_rate_card_amount():
    assert quote('C', 18) == 4750


def test_quote_rejects_invalid_input():
    for zone, weight in [("D", 1), ("A", -0.1), ("A", 30.01)]:
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")


def test_quote_many():
    assert quote_many([("A", 1), ("C", 16)]) == 580 + 4400
    assert quote_many([]) == 0


def test_is_heavy():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
