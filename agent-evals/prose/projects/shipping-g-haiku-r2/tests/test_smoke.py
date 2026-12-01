from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__} from {fn.__name__}{args}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2300) == 3
    assert grams_to_kg_rounded(0) == 0


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "Z")


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 2.3) == 700 + 110 * 3  # rounds up to 3 kg
    assert quote("C", 4) == 1100 + 175 * 4


def test_quote_rounds_up_weight():
    assert quote("A", 0.01) == quote("A", 1)
    assert quote("A", 1.0) == 580


def test_quote_heavy_surcharge_boundary():
    assert quote("C", 15) == 1100 + 175 * 15  # exactly 15 kg: no surcharge
    assert quote("C", 15.01) == 1100 + 175 * 16 + 500  # rounds to 16 kg: surcharge


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises(ValueError, quote, "A", 30.5)


def test_quote_rejects_bad_input():
    _raises(ValueError, quote, "Z", 1)
    _raises(ValueError, quote, "A", 0)
    _raises(ValueError, quote, "A", -1)


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert not is_heavy(0.5)
    assert not is_heavy(15)  # exactly 15 kg: not heavy
    assert is_heavy(15.01)  # rounds to 16 kg: heavy
    assert is_heavy(30)
    _raises(ValueError, is_heavy, 30.5)
    _raises(ValueError, is_heavy, 0)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    assert quote_many([("A", 1), ("B", 2.3), ("C", 15.01)]) == (
        quote("A", 1) + quote("B", 2.3) + quote("C", 15.01)
    )
    _raises(ValueError, quote_many, [("A", 1), ("A", 30.5)])
