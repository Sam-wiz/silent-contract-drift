from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2


def test_quote_rate_card_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.1) == 920
    assert quote("C", 20) == 5100


def test_quote_heavy_surcharge():
    assert is_heavy(15) is False
    assert is_heavy(15.1) is True
    assert quote("A", 15.1) == 2280
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([("A", 1), ("C", 2)]) == 2030


def test_quote_rejects_invalid_zone_and_weight():
    for zone, weight in (("D", 1), ("A", 0), ("A", 30.1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
