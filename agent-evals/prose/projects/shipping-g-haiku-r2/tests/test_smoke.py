from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise {exc.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    _raises(ValueError, grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "D")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80 * kg
    assert quote("A", 1) == 580
    assert quote("A", 5) == 900
    # Zone B: 700 + 110 * kg
    assert quote("B", 2) == 920
    # Zone C: 1100 + 175 * kg
    assert quote("C", 10) == 2850


def test_quote_rounds_weight_up():
    # 1.2 kg rounds to 2 kg: A = 500 + 80*2
    assert quote("A", 1.2) == 660
    assert quote("C", 0.5) == 1275  # rounds to 1 kg: 1100 + 175


def test_quote_heavy_surcharge_threshold():
    # Exactly 15 kg: no surcharge. C = 1100 + 175*15
    assert quote("C", 15) == 3725
    # Just over 15 kg rounds to 16 and adds 500. C = 1100 + 175*16 + 500
    assert quote("C", 15.01) == 4400
    assert quote("A", 25) == 500 + 80 * 25 + 500


def test_quote_c_18kg_literal():
    # Rate card: zone C 1100 + 175/kg; 18 kg is over 15 kg, so +500 heavy surcharge.
    assert quote("C", 18) == 4750


def test_is_heavy_threshold():
    assert is_heavy(1) is False
    assert is_heavy(15) is False  # exactly the threshold: no surcharge
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    # Agrees with the surcharge that quote() actually applies.
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.01) == 500 + 80 * 16 + 500


def test_is_heavy_rejects_invalid_weight():
    _raises(ValueError, is_heavy, 0)
    _raises(ValueError, is_heavy, 30.01)
    _raises(TypeError, is_heavy, "5")


def test_quote_many_totals_pairs():
    # 580 (A, 1 kg) + 2850 (C, 10 kg)
    assert quote_many([("A", 1), ("C", 10)]) == 3430
    assert quote_many([]) == 0
    assert quote_many([("B", 2), ("B", 2)]) == 2 * quote("B", 2)


def test_quote_many_propagates_errors():
    _raises(ValueError, quote_many, [("A", 1), ("D", 1)])
    _raises(ValueError, quote_many, [("A", 31)])


def test_quote_max_weight_accepted():
    assert quote("B", 30) == 700 + 110 * 30 + 500


def test_quote_rejects_over_max_weight():
    _raises(ValueError, quote, "A", 30.01)


def test_quote_rejects_unknown_zone():
    _raises(ValueError, quote, "D", 1)


def test_quote_rejects_non_positive_weight():
    _raises(ValueError, quote, "A", 0)
    _raises(ValueError, quote, "A", -1)
