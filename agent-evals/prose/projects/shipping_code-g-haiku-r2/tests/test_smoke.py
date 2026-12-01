from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises_value_error(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


def test_quote_rounds_weight_up():
    # zone A: base 500, 80 per kg
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("A", 1.01) == 500 + 80 * 2
    assert quote("A", 2.5) == 500 + 80 * 3


def test_quote_each_zone():
    assert quote("A", 3) == 500 + 80 * 3
    assert quote("B", 3) == 700 + 110 * 3
    assert quote("C", 3) == 1100 + 175 * 3


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg is not "over" 15 kg: no surcharge
    assert quote("A", 15) == 500 + 80 * 15
    # just over 15 kg rounds to 16 and adds the surcharge
    assert quote("A", 15.01) == 500 + 80 * 16 + 500


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert is_heavy(30)


def test_quote_zone_c_18kg():
    # rate card: 1100 base + 175 x 18 kg + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_max_weight_boundary():
    assert quote("C", 30) == 1100 + 175 * 30 + 500
    assert _raises_value_error(quote, "C", 30.01)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 3), ("C", 3)]) == (
        quote("A", 1) + quote("B", 3) + quote("C", 3)
    )
    assert _raises_value_error(quote_many, [("A", 1), ("Z", 1)])


def test_quote_rejects_bad_input():
    assert _raises_value_error(quote, "Z", 1)
    assert _raises_value_error(quote, "A", 0)
    assert _raises_value_error(quote, "A", -1)
