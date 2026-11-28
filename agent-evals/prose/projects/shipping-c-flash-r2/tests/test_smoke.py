from shipping import is_heavy, quote, quote_many, zone_for
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_quote():
    # zone A: 500 base + 80/kg
    assert quote("A", 1) == 580
    assert quote("A", 2.5) == 740  # weight rounds up to 3 kg
    assert quote("B", 4) == 700 + 110 * 4
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_heavy_and_limit():
    assert quote("A", 16) == 500 + 80 * 16 + 500
    assert quote("A", 15) == 500 + 80 * 15
    try:
        quote("A", 30.1)
    except ValueError:
        pass
    else:
        raise AssertionError("over 30 kg must raise")


def test_is_heavy():
    assert not is_heavy(15)
    assert is_heavy(15.1)
    assert is_heavy(30)


def test_quote_c_18kg_rate_card():
    # Rate card: C base 1100 + 175/kg * 18 + 500 heavy surcharge = 4750
    assert quote("C", 18) == 4750


def test_quote_many():
    parcels = [("A", 1), ("B", 2), ("C", 3)]
    assert quote_many(parcels) == quote("A", 1) + quote("B", 2) + quote("C", 3)
    assert quote_many([]) == 0


def test_quote_bad_zone():
    try:
        quote("Z", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown zone must raise")


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"
