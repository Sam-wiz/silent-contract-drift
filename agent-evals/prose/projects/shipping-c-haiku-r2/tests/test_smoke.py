from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    # Stdlib-only stand-in for pytest.raises, so check.py needs no pytest.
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
    assert grams_to_kg_rounded(20000) == 20
    assert grams_to_kg_rounded(20500) == 21


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "D")


def test_rate_card_constants():
    # Mirrors docs/RATES.md (revised 2026-09).
    assert RATES == {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}
    assert HEAVY_THRESHOLD_KG == 15
    assert HEAVY_SURCHARGE == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_base_plus_per_kg():
    assert quote("A", 1.0) == 580      # 500 + 80*1
    assert quote("B", 3) == 1030       # 700 + 110*3
    assert quote("C", 2) == 1450       # 1100 + 175*2


def test_quote_rounds_weight_up():
    assert quote("A", 1.2) == 660      # billed as 2 kg: 500 + 160
    assert quote("C", 0.01) == 1275    # billed as 1 kg: 1100 + 175


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 1700      # exactly 15 kg: no surcharge (500 + 1200)
    assert quote("A", 15.5) == 2280    # billed 16 kg: 500 + 1280 + 500
    assert quote("A", 20.5) == 2680    # billed 21 kg: 500 + 1680 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 6850      # 1100 + 5250 + 500 surcharge
    _raises_value_error(quote, "C", 30.5)


def test_quote_rejects_bad_input():
    _raises_value_error(quote, "D", 1)
    _raises_value_error(quote, "A", 0)
    _raises_value_error(quote, "A", -1)


def test_quote_many_totals_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1.0), ("B", 3), ("C", 2)]) == 580 + 1030 + 1450
    assert quote_many([("A", 20.5), ("C", 30)]) == 2680 + 6850


def test_quote_many_rejects_invalid_parcel():
    _raises_value_error(quote_many, [("A", 1), ("D", 1)])
    _raises_value_error(quote_many, [("C", 31)])


def test_is_heavy_threshold():
    assert is_heavy(0.5) is False
    assert is_heavy(15) is False       # exactly 15 kg: no surcharge
    assert is_heavy(15.5) is True
    assert is_heavy(30) is True


def test_is_heavy_agrees_with_quote_surcharge():
    # Heavy parcels pay exactly HEAVY_SURCHARGE on top of base + per-kg.
    for zone in RATES:
        base, per_kg = RATES[zone]
        for weight in (1, 15, 15.5, 30):
            surcharge = HEAVY_SURCHARGE if is_heavy(weight) else 0
            assert quote(zone, weight) == base + per_kg * int(-(-weight // 1)) + surcharge


def test_is_heavy_rejects_invalid_weight():
    _raises_value_error(is_heavy, 0)
    _raises_value_error(is_heavy, 30.5)


def test_quote_c_18kg_matches_rate_card():
    # docs/RATES.md (revised 2026-09): zone C 18 kg, heavy.
    assert quote("C", 18) == 4750
