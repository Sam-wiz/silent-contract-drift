from shipping import zone_for
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded
from shipping import quote
from shipping.quote import is_heavy, quote_many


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
    assert quote("C", 20) == 5100
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_and_limit():
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("A", 30) == 500 + 80 * 30 + 500
    for zone, weight in (("Z", 1), ("A", 30.1), ("A", 0)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")


def test_quote_many():
    assert quote_many([("A", 1), ("B", 1.01), ("C", 20)]) == 580 + 920 + 5100
    assert quote_many([]) == 0
