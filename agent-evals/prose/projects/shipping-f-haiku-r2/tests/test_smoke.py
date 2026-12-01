from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20500) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(zone_name, "D")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80/kg
    assert quote("A", 1) == 580
    assert quote("A", 5) == 900
    # Zone B: 700 + 110/kg
    assert quote("B", 3) == 1030
    # Zone C: 1100 + 175/kg
    assert quote("C", 10) == 2850


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == quote("A", 2)
    assert quote("B", 0.5) == quote("B", 1)
    assert quote("C", 4.2) == quote("C", 5)


def test_quote_heavy_surcharge_boundary():
    # 15 kg: no surcharge. 15.01 rounds to 16: surcharge applies.
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.01) == 500 + 80 * 16 + 500
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises(quote, "A", 30.01)
    _raises(quote, "C", 31)


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(16)
    assert is_heavy(30)
    # Matches the surcharge that quote() applies at the boundary.
    assert quote("B", 15) == 700 + 110 * 15
    assert quote("B", 15.01) == 700 + 110 * 16 + 500


def test_quote_c_18kg_literal():
    # 2026-09 rate card: 1100 base + 175/kg x 18 kg + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 3), ("C", 10)]) == 580 + 1030 + 2850
    assert quote_many([("C", 15.01), ("A", 2)]) == quote("C", 15.01) + quote("A", 2)
    _raises(quote_many, [("A", 1), ("D", 1)])
    _raises(quote_many, [("A", 31)])


def test_quote_rejects_bad_input():
    _raises(quote, "D", 1)
    _raises(quote, "A", 0)
    _raises(quote, "A", -1)
