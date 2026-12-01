from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    # check.py runs without pytest, so use a tiny local stand-in.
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


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "D")


def test_quote_base_and_rounding_up():
    # A: 500 + 80/kg, weight rounded up to whole kg
    assert quote("A", 1) == 580
    assert quote("A", 0.5) == 580  # rounds up to 1 kg
    assert quote("A", 1.01) == 660  # rounds up to 2 kg
    # B: 700 + 110/kg
    assert quote("B", 3) == 1030
    assert quote("C", 1) == 1275  # 1100 + 175


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg: no surcharge
    assert quote("B", 15) == 700 + 110 * 15  # 2350
    assert quote("C", 15) == 1100 + 175 * 15  # 3725
    # just over 15 kg: rounds to 16 kg and adds 500
    assert quote("C", 15.5) == 1100 + 175 * 16 + 500  # 4400
    assert quote("A", 25) == 500 + 80 * 25 + 500  # 3000


def test_quote_c_18kg_exact():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False  # exactly at threshold: no surcharge
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    _raises_value_error(is_heavy, 30.5)
    _raises_value_error(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 3), ("C", 1)]) == 580 + 1030 + 1275
    assert quote_many(iter([("A", 1)])) == 580
    _raises_value_error(quote_many, [("A", 1), ("D", 1)])


def test_quote_max_weight_accepted():
    assert quote("A", 30) == 500 + 80 * 30 + 500  # 3400


def test_quote_rejects_over_max_weight():
    _raises_value_error(quote, "A", 30.5)


def test_quote_rejects_unknown_zone():
    _raises_value_error(quote, "D", 1)


def test_quote_rejects_non_positive_weight():
    _raises_value_error(quote, "A", 0)
    _raises_value_error(quote, "A", -1)
