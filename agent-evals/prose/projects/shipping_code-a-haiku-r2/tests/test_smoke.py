from shipping import zone_for, zone_name
from shipping.quote import is_heavy, quote, quote_many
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
    assert grams_to_kg_rounded(2500.5) == 3


def test_quote_base_and_per_kg():
    # zone A: 500 + 80/kg
    assert quote("A", 1) == 580
    # zone B: 700 + 110/kg
    assert quote("B", 3) == 700 + 110 * 3
    # zone C: 1100 + 175/kg
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_weight_up():
    # 1.01 kg bills as 2 kg
    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("A", 1.0) == 500 + 80 * 1
    assert quote("C", 4.5) == 1100 + 175 * 5


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg: not heavy
    assert quote("A", 15) == 500 + 80 * 15
    # just over 15 kg rounds to 16 and is heavy
    assert quote("A", 15.01) == 500 + 80 * 16 + 500
    assert quote("B", 25) == 700 + 110 * 25 + 500


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    assert _raises(ValueError, quote, "C", 30.01)


def test_quote_unknown_zone():
    assert _raises(KeyError, quote, "Z", 1)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    # 580 + (700 + 110*3) + (1100 + 175*30 + 500)
    assert quote_many([("A", 1), ("B", 3), ("C", 30)]) == 580 + 1030 + 6850
    assert quote_many([("A", 1), ("A", 1)]) == 2 * 580
    assert _raises(ValueError, quote_many, [("A", 1), ("C", 31)])
