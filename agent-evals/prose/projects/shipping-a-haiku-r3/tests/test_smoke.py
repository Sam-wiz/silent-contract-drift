from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21
    _raises(ValueError, grams_to_kg_rounded, -1)


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


def test_quote_basic():
    assert quote("A", 1) == 500 + 80 * 1  # 580
    assert quote("B", 3) == 700 + 110 * 3  # 1030
    assert quote("C", 2) == 900 + 150 * 2  # 1200


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580  # rounds to 1 kg
    assert quote("A", 1.0) == 580
    assert quote("A", 1.01) == 500 + 80 * 2  # rounds to 2 kg
    assert quote("C", 4.2) == 900 + 150 * 5


def test_quote_heavy_surcharge_threshold():
    assert quote("C", 20) == 900 + 150 * 20  # exactly 20 kg: no surcharge
    assert quote("C", 20.5) == 900 + 150 * 21 + 500  # over 20 kg: +500


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 3600


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500  # accepted
    _raises(ValueError, quote, "A", 30.01)


def test_quote_rejects_bad_input():
    _raises(ValueError, quote, "Z", 1)
    _raises(ValueError, quote, "A", 0)
    _raises(ValueError, quote, "A", -1)


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(20)  # exactly 20 kg: no surcharge
    assert is_heavy(20.5)
    assert is_heavy(30)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 3), ("C", 20.5)]) == 580 + 1030 + 4550
    _raises(ValueError, quote_many, [("A", 1), ("Z", 1)])
