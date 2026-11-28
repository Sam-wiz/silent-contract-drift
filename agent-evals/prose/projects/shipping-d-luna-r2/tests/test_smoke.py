from shipping import quote, zone_for
from shipping.quote import is_heavy
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_names():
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
    assert quote("A", 1.01) == 660


def test_zone_c_quote_at_18_kg():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_starts_over_15_kg():
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("C", 2)]) == 500 + 80 + 1100 + 2 * 175
    assert quote_many([]) == 0


def test_quote_rejects_over_limit():
    try:
        quote("C", 30.01)
    except ValueError:
        return
    raise AssertionError("expected ValueError for parcels over 30 kg")
