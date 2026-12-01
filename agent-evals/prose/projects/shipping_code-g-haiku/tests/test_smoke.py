from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(3200) == 4
    assert isinstance(grams_to_kg_rounded(2500), int)
    assert _raises(grams_to_kg_rounded, -1)


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_base_and_per_kg():
    # zone A: 500 base + 80 per kg
    assert quote("A", 1) == 580
    # zone B: 700 base + 110 per kg
    assert quote("B", 1) == 810
    # zone C: 1100 base + 175 per kg
    assert quote("C", 1) == 1275


def test_quote_rounds_weight_up():
    # 3.2 kg bills as 4 kg: 700 + 110 * 4 = 1140
    assert quote("B", 3.2) == 1140
    # 0.1 kg bills as 1 kg
    assert quote("A", 0.1) == quote("A", 1) == 580


def test_quote_exact_whole_kg_not_bumped():
    # 3.0 kg bills as 3 kg: 500 + 80 * 3 = 740
    assert quote("A", 3.0) == 740


def test_quote_heavy_surcharge_threshold():
    # 15 kg is not over HEAVY_OVER_KG (15): 1100 + 175 * 15 = 3725
    assert quote("C", 15) == 3725
    # 15.5 kg bills as 16 kg, which is over 15: 1100 + 175 * 16 + 500 = 4400
    assert quote("C", 15.5) == 4400


def test_quote_max_weight():
    # 30 kg is accepted and is heavy: 1100 + 175 * 30 + 500 = 6850
    assert quote("C", 30) == 6850
    # 30.5 kg bills as 31 kg, which is over MAX_KG
    assert _raises(quote, "C", 30.5)


def test_quote_rejects_bad_input():
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)


def test_quote_returns_int_cents():
    assert isinstance(quote("B", 2.5), int)


def test_is_heavy_threshold():
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    # 15.5 bills as 16 kg, which is over 15
    assert is_heavy(15.5) is True
    assert is_heavy(30) is True
    assert _raises(is_heavy, 30.5)
    assert _raises(is_heavy, 0)


def test_quote_zone_c_18kg_literal():
    # zone C, 18 kg (heavy): 1100 + 175 * 18 + 500 = 4750
    assert quote("C", 18) == 4750


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("B", 3.2), ("C", 15.5)]) == 580 + 1140 + 4400


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_propagates_errors():
    assert _raises(quote_many, [("A", 1), ("Z", 1)])
    assert _raises(quote_many, [("A", 1), ("C", 30.5)])
