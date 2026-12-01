from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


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


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_zone_name_unknown_rejected():
    _raises_value_error(zone_name, "D")


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3


def test_grams_to_kg_rounded_negative_rejected():
    _raises_value_error(grams_to_kg_rounded, -1)


# Expected values worked out by hand from docs/RATES.md.


def test_quote_base_plus_per_kg():
    assert quote("A", 1) == 500 + 80 * 1  # 580
    assert quote("B", 2) == 700 + 110 * 2  # 920
    assert quote("C", 2) == 1100 + 175 * 2  # 1450


def test_quote_rounds_weight_up():
    assert quote("A", 0.2) == 580  # billed as 1 kg
    assert quote("B", 2.5) == 700 + 110 * 3  # billed as 3 kg = 1030


def test_quote_heavy_surcharge_threshold():
    assert quote("C", 15) == 1100 + 175 * 15  # exactly 15 kg: no surcharge, 3725
    assert quote("C", 15.1) == 1100 + 175 * 16 + 500  # billed 16 kg: 4400


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False  # exactly 15 kg: no surcharge
    assert is_heavy(15.1) is True  # rounds up to 16 kg
    assert is_heavy(30) is True


def test_quote_max_weight_accepted():
    assert quote("A", 30) == 500 + 80 * 30 + 500  # 3400


def test_quote_over_max_weight_rejected():
    _raises_value_error(quote, "A", 30.5)


def test_quote_unknown_zone_rejected():
    _raises_value_error(quote, "D", 1)


def test_quote_non_positive_weight_rejected():
    _raises_value_error(quote, "A", 0)


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("C", 15.1)]) == 580 + (1100 + 175 * 16 + 500)  # 580 + 4400 = 4980
    assert quote_many([("B", 2), ("B", 2)]) == 920 * 2


def test_quote_many_invalid_parcel_rejected():
    _raises_value_error(quote_many, [("A", 1), ("D", 1)])
