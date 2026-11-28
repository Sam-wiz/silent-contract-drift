from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 580      # 500 + 80*1
    assert quote("B", 3) == 1030     # 700 + 110*3
    assert quote("C", 2) == 1450     # 1100 + 175*2


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580    # rounds to 1 kg
    assert quote("A", 1.01) == 660   # rounds to 2 kg
    assert quote("C", 2.9) == 1625   # rounds to 3 kg -> 1100 + 175*3


def test_quote_heavy_surcharge_threshold():
    assert quote("C", 15) == 3725       # exactly 15 kg: no surcharge (1100 + 175*15)
    assert quote("C", 15.01) == 4400    # rounds to 16 kg: 1100 + 175*16 + 500
    assert quote("A", 30) == 3400       # 500 + 80*30 + 500


def test_quote_c_18_kg_literal():
    assert quote("C", 18) == 4750       # rate card: 1100 + 175*18 + 500 heavy surcharge


def test_quote_rejects_over_30_kg():
    assert quote("A", 30.0) == 3400     # 30 kg is accepted
    assert _raises(quote, "A", 30.5)    # rounds to 31 kg
    assert _raises(quote, "B", 31)


def test_quote_rejects_bad_input():
    assert _raises(quote, "D", 1)       # unknown zone
    assert _raises(quote, "A", 0)       # non-positive weight
    assert _raises(quote, "A", -1)


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False        # exactly 15 kg: no surcharge
    assert is_heavy(15.01) is True      # rounds to 16 kg
    assert is_heavy(30) is True
    assert _raises(is_heavy, 0)
    assert _raises(is_heavy, 30.5)      # not accepted


def test_quote_many():
    assert quote_many([("A", 1), ("B", 3), ("C", 2)]) == 580 + 1030 + 1450
    assert quote_many([]) == 0
    assert quote_many([("A", 30), ("C", 16)]) == 3400 + (1100 + 175 * 16 + 500)
    assert _raises(quote_many, [("A", 1), ("D", 1)])    # error from quote propagates
    assert _raises(quote_many, [("A", 31)])


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "D")


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0
    assert _raises(grams_to_kg_rounded, -1)


def test_fmt():
    assert fmt(1234) == "$12.34"
