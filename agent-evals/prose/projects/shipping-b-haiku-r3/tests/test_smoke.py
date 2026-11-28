from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(fn, *args):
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
    assert _raises(zone_name, "D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2300) == 3
    assert _raises(grams_to_kg_rounded, -1)


def test_quote_base_and_rounding():
    # base + per_kg * ceil(weight)
    assert quote("A", 1) == 500 + 80
    assert quote("A", 0.5) == 500 + 80          # rounds up to 1 kg
    assert quote("A", 2.3) == 500 + 80 * 3      # rounds up to 3 kg
    assert quote("B", 1) == 700 + 110
    assert quote("C", 4) == 900 + 150 * 4


def test_quote_c_18kg_literal():
    # Literal from the rate card: 900 base + 150 * 18 kg, no surcharge.
    assert quote("C", 18) == 3600


def test_quote_heavy_surcharge_threshold():
    # exactly 20 kg: no surcharge
    assert quote("C", 20) == 900 + 150 * 20
    # just over 20 kg: rounds to 21 and adds the surcharge
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("B", 20.1) == 700 + 110 * 21 + 500


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500
    assert quote("B", 30) == 700 + 110 * 30 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500
    assert _raises(quote, "A", 30.1)
    assert _raises(quote, "C", 31)


def test_quote_rejects_unknown_zone():
    assert _raises(quote, "D", 1)


def test_quote_rejects_bad_weight():
    for weight in [0, -1, float("nan"), float("inf")]:
        assert _raises(quote, "A", weight), weight


def test_quote_returns_int_cents():
    assert isinstance(quote("A", 2.5), int)


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(20)      # exactly 20 kg is not heavy
    assert is_heavy(20.1)
    assert is_heavy(30)
    # agrees with the surcharge that quote() applies
    assert quote("A", 20.5) - (500 + 80 * 21) == 500
    assert quote("A", 20) - (500 + 80 * 20) == 0


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1)
    # 580 + 1030 + 4550
    assert quote_many([("A", 1), ("B", 2.3), ("C", 20.5)]) == 6160
    assert _raises(quote_many, [("A", 1), ("D", 1)])
