from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(zone_name, "Z")


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError from {fn.__name__}{args}")


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 580          # 500 + 80*1
    assert quote("B", 2) == 920          # 700 + 110*2
    assert quote("C", 3) == 1625         # 1100 + 175*3


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580        # billed as 1 kg
    assert quote("A", 1.01) == 660       # billed as 2 kg
    assert quote("B", 3.2) == 1140       # billed as 4 kg: 700 + 440


def test_quote_heavy_surcharge_threshold():
    assert quote("B", 15) == 2350        # 700 + 110*15, not over 15 kg
    assert quote("B", 15.5) == 2960      # billed 16 kg: 700 + 1760 + 500
    assert quote("C", 15) == 3725        # 1100 + 175*15, not over 15 kg
    assert quote("C", 20) == 5100        # 1100 + 3500 + 500
    assert quote("C", 20.5) == 5275      # billed 21 kg: 1100 + 3675 + 500
    assert quote("B", 21) == 3510        # 700 + 2310 + 500


def test_quote_max_weight():
    assert quote("A", 30) == 3400        # 500 + 2400 + 500
    _raises(quote, "A", 30.5)


def test_quote_rejects_unknown_zone_and_bad_weight():
    _raises(quote, "Z", 1)
    _raises(quote, "A", 0)
    _raises(quote, "A", -1)


def test_quote_returns_int_cents():
    assert isinstance(quote("A", 1.5), int)


def test_is_heavy():
    assert is_heavy(15) is False         # billed 15, not over 15 kg
    assert is_heavy(15.01) is True       # billed 16
    assert is_heavy(1) is False
    assert is_heavy(30) is True


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2)]) == 580 + 920
    assert quote_many([("C", 21)]) == 5275   # 1100 + 175*21 + 500 surcharge
    _raises(quote_many, [("A", 1), ("Z", 1)])
