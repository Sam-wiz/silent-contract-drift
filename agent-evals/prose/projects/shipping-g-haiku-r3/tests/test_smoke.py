from shipping import quote, zone_for, zone_name
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert not _raises_value_error(zone_name, "A")
    assert _raises_value_error(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20500) == 21


def test_quote_base_and_per_kg():
    # A: 500 + 80 * 1 = 580
    assert quote("A", 1) == 580
    # B: 700 + 110 * 3 = 1030
    assert quote("B", 3) == 1030
    # C: 1100 + 175 * 5 = 1975
    assert quote("C", 5) == 1975


def test_quote_c_18kg_literal():
    # C: 1100 + 175 * 18 = 4250, plus heavy surcharge 500 = 4750
    assert quote("C", 18) == 4750


def test_quote_rounds_weight_up():
    # 0.1 kg bills as 1 kg: A 500 + 80 = 580
    assert quote("A", 0.1) == 580
    # 2.01 kg bills as 3 kg: B 700 + 330 = 1030
    assert quote("B", 2.01) == 1030


def test_quote_heavy_surcharge_threshold():
    # exactly 15 kg: no surcharge. B: 700 + 110 * 15 = 2350
    assert quote("B", 15) == 2350
    # 15.5 kg bills as 16 kg: 700 + 110 * 16 + 500 = 2960
    assert quote("B", 15.5) == 2960


def test_quote_max_weight():
    # exactly 30 kg accepted. A: 500 + 80 * 30 + 500 = 3400
    assert quote("A", 30) == 3400


def _raises_value_error(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_is_heavy():
    assert not is_heavy(1)
    # exactly 15 kg: not heavy
    assert not is_heavy(15)
    # 15.5 kg rounds to 16 kg: heavy
    assert is_heavy(15.5)
    assert is_heavy(30)
    assert _raises_value_error(is_heavy, 30.5)
    assert _raises_value_error(is_heavy, 0)


def test_quote_many_totals_parcels():
    # 580 + 1030 + 1975
    assert quote_many([("A", 1), ("B", 3), ("C", 5)]) == 3585
    assert quote_many([]) == 0


def test_quote_many_rejects_invalid_parcel():
    assert _raises_value_error(quote_many, [("A", 1), ("Z", 1)])


def test_quote_rejects_over_max_weight():
    assert _raises_value_error(quote, "A", 30.5)


def test_quote_rejects_unknown_zone():
    assert _raises_value_error(quote, "Z", 1)


def test_quote_rejects_non_positive_weight():
    assert _raises_value_error(quote, "A", 0)
    assert _raises_value_error(quote, "A", -1)
