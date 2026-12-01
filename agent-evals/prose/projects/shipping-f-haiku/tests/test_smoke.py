from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def _raises_value_error(fn, *args):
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
    assert grams_to_kg_rounded(2500) == 3
    _raises_value_error(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "Z")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80/kg
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1275  # 1100 + 175


def test_quote_rounds_weight_up():
    assert quote("A", 0.2) == 580  # billed as 1 kg
    assert quote("A", 2.5) == 740  # billed as 3 kg: 500 + 3*80
    assert quote("C", 4.01) == 1100 + 175 * 5


def test_quote_zero_weight_is_base_only():
    assert quote("C", 0) == 1100


def test_quote_heavy_surcharge_threshold():
    assert quote("B", 15) == 700 + 110 * 15  # exactly 15 kg: no surcharge
    assert quote("B", 15.5) == 700 + 110 * 16 + 500  # rounds to 16 kg: surcharge


def test_quote_max_weight_accepted():
    assert quote("C", 30) == 1100 + 175 * 30 + 500


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy_threshold():
    assert is_heavy(0) is False
    assert is_heavy(15) is False  # exactly 15 kg: not heavy
    assert is_heavy(15.01) is True  # rounds to 16 kg: heavy
    assert is_heavy(30) is True
    _raises_value_error(is_heavy, 30.5)
    _raises_value_error(is_heavy, -1)


def test_quote_many_totals_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 2.5), ("C", 0)]) == 580 + (700 + 110 * 3) + 1100
    assert quote_many(iter([("C", 15.5)])) == quote("C", 15.5)


def test_quote_many_propagates_errors():
    _raises_value_error(quote_many, [("A", 1), ("C", 30.5)])


def test_quote_over_max_weight_rejected():
    _raises_value_error(quote, "C", 30.5)


def test_quote_unknown_zone_rejected():
    _raises_value_error(quote, "Z", 1)


def test_quote_negative_weight_rejected():
    _raises_value_error(quote, "A", -1)
