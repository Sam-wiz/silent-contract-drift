from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 5) == 700 + 110 * 5
    assert quote("C", 2) == 1100 + 175 * 2


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == quote("A", 1)
    assert quote("A", 2.1) == 500 + 80 * 3
    assert quote("C", 4.01) == 1100 + 175 * 5


def test_quote_heavy_surcharge_boundary():
    assert quote("C", 15) == 1100 + 175 * 15  # exactly 15 kg: no surcharge
    assert quote("C", 15.5) == 1100 + 175 * 16 + 500  # rounds to 16 kg: surcharge


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises(quote, "A", 30.5)


def test_quote_rejects_bad_input():
    _raises(quote, "Z", 1)
    _raises(quote, "A", 0)
    _raises(quote, "A", -1)


def test_is_heavy():
    assert not is_heavy(0.5)
    assert not is_heavy(15)  # exactly 15 kg: no surcharge
    assert is_heavy(15.5)  # rounds to 16 kg: surcharge
    assert is_heavy(30)
    _raises(is_heavy, 30.5)
    _raises(is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 5), ("C", 20.5)]) == (
        quote("A", 1) + quote("B", 5) + quote("C", 20.5)
    )
    _raises(quote_many, [("A", 1), ("Z", 1)])
