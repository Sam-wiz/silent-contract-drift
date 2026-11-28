from shipping import quote, quote_many, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_up():
    # A: 500 base + 80/kg, 1.2 kg rounds up to 2
    assert quote("A", 1.2) == 500 + 80 * 2
    assert quote("A", 1.0) == 500 + 80


def test_quote_zones():
    assert quote("B", 2) == 700 + 110 * 2
    assert quote("C", 3) == 900 + 150 * 3


def test_quote_heavy_surcharge():
    # exactly 20 kg: no surcharge; over 20 kg: +500
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("A", 20.1) == 500 + 80 * 21 + 500


def test_quote_over_limit():
    try:
        quote("A", 30.1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError over 30 kg")


def test_quote_c_18kg_rate_card():
    # C: 900 base + 150/kg × 18 = 3600
    assert quote("C", 18) == 3600


def test_quote_many():
    parcels = [("A", 1), ("B", 2.5), ("C", 1)]
    assert quote_many(parcels) == quote("A", 1) + quote("B", 2.5) + quote("C", 1)
    assert quote_many([]) == 0


def test_quote_unknown_zone():
    try:
        quote("Z", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for unknown zone")
