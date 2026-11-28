from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0


def test_quote_rounds_weight_up():
    assert quote("A", 2.1) == 500 + 80 * 3  # 740
    assert quote("B", 1.0) == 700 + 110 * 1


def test_quote_heavy_surcharge():
    assert quote("C", 25) == 900 + 150 * 25 + 500
    assert quote("C", 20) == 900 + 150 * 20  # 20 kg is not "over 20"


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 3600


def test_is_heavy():
    assert not is_heavy(20)
    assert is_heavy(20.1)
    assert is_heavy(25)


def test_quote_many():
    parcels = [("A", 1), ("B", 2), ("C", 25)]
    assert quote_many(parcels) == sum(quote(z, w) for z, w in parcels)
    assert quote_many([]) == 0


def test_quote_over_limit_rejected():
    try:
        quote("A", 30.1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
