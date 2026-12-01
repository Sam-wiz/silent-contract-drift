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
    # zone A: base 500, 80 per kg
    assert quote("A", 0.5) == 580   # rounds up to 1 kg
    assert quote("A", 1) == 580
    assert quote("A", 1.01) == 660  # rounds up to 2 kg
    # zone B: base 700, 110 per kg
    assert quote("B", 5) == 1250
    # zone C (revised 2026-09): base 1100, 175 per kg
    assert quote("C", 2.5) == 1100 + 175 * 3  # rounds up to 3 kg


def test_quote_heavy_surcharge_boundary():
    # HEAVY_OVER_KG is 15 (revised 2026-09): 15 kg is not over it, no surcharge
    assert quote("A", 15) == 500 + 80 * 15
    # 15.5 kg rounds to 16 kg, which is over 15: surcharge applies
    assert quote("A", 15.5) == 500 + 80 * 16 + 500
    assert quote("C", 25) == 1100 + 175 * 25 + 500


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    _raises_value_error(quote, "A", 30.1)


def test_quote_rejects_bad_input():
    _raises_value_error(quote, "Z", 1)
    _raises_value_error(quote, "A", 0)
    _raises_value_error(quote, "A", -1)


def test_quote_returns_int_cents():
    assert isinstance(quote("B", 3.2), int)


def test_is_heavy():
    # HEAVY_OVER_KG is 15 (revised 2026-09)
    assert is_heavy(0.5) is False
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True   # rounds to 16 kg
    assert is_heavy(30) is True
    _raises_value_error(is_heavy, 30.1)
    _raises_value_error(is_heavy, 0)


def test_quote_c_18kg_literal():
    # zone C at 18 kg under the 2026-09 card: 1100 + 175 * 18 + 500 heavy surcharge
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    # 580 (A, 0.5 kg) + 1250 (B, 5 kg) + 5975 (C, 25 kg, heavy, revised card)
    assert quote_many([("A", 0.5), ("B", 5), ("C", 25)]) == 7805
    _raises_value_error(quote_many, [("A", 1), ("A", 30.1)])
