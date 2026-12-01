from shipping import zone_for, zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def raises_value_error(fn, *args):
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
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    raises_value_error(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    raises_value_error(zone_name, "Z")


def test_quote_base_and_per_kg():
    # A: 500 + 80*1
    assert quote("A", 1) == 580
    # B: 700 + 110*5
    assert quote("B", 5) == 1250
    # C: 1100 + 175*10
    assert quote("C", 10) == 2850


def test_quote_rounds_weight_up():
    # 1.01 kg bills as 2 kg: A -> 500 + 80*2
    assert quote("A", 1.01) == 660
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge_threshold():
    # exactly 15 kg: no surcharge. C: 1100 + 175*15
    assert quote("C", 15) == 3725
    # 15.01 kg rounds to 16: surcharge applies. C: 1100 + 175*16 + 500
    assert quote("C", 15.01) == 4400
    # 20 kg is also surcharged. C: 1100 + 175*20 + 500
    assert quote("C", 20) == 5100


def test_quote_c_18kg_literal():
    # Rate card: C base 1100 + 175/kg, 18 kg rounds to 18, heavy surcharge 500
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    raises_value_error(is_heavy, 30.01)
    raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 5), ("C", 10)]) == 580 + 1250 + 2850
    assert quote_many([("A", 1.01)]) == quote("A", 1.01)
    raises_value_error(quote_many, [("A", 1), ("Z", 1)])
    raises_value_error(quote_many, [("A", 31)])


def test_quote_max_weight_accepted():
    # 30 kg exactly is accepted. A: 500 + 80*30 + 500
    assert quote("A", 30) == 3400


def test_quote_over_max_weight_rejected():
    raises_value_error(quote, "A", 30.01)


def test_quote_rejects_unknown_zone_and_bad_weight():
    raises_value_error(quote, "Z", 1)
    raises_value_error(quote, "A", 0)
    raises_value_error(quote, "A", -1)
