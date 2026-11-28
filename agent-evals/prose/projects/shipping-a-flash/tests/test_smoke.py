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
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_quote_rounds_weight_up():
    assert quote("A", 0.1) == 500 + 80  # 0.1 kg -> 1 kg
    assert quote("A", 1.0) == 580
    assert quote("B", 2.5) == 700 + 110 * 3


def test_quote_rate_card():
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1050


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("A", 21) == 500 + 80 * 21 + 500
    assert quote("A", 20.1) == 500 + 80 * 21 + 500


def test_quote_rejects_over_30kg():
    for w in (30.1, 31, 100):
        try:
            quote("A", w)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {w} kg")
    assert quote("A", 30) == 500 + 80 * 30 + 500


def test_is_heavy():
    assert not is_heavy(0)
    assert not is_heavy(20)
    assert not is_heavy(19.9)
    assert is_heavy(20.1)
    assert is_heavy(21)


def test_quote_c_18kg_rate_card_literal():
    assert quote("C", 18) == 3600


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 1), ("C", 1)]) == 580 + 810 + 1050
    assert quote_many([("A", 25)]) == quote("A", 25)


def test_quote_unknown_zone():
    try:
        quote("Z", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for unknown zone")
