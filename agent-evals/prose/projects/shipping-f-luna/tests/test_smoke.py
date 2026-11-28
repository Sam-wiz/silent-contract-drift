from shipping import quote, quote_many, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 500 + 2 * 80


def test_quote_zone_rates_and_heavy_surcharge():
    assert quote("B", 20) == 700 + 20 * 110 + 500
    assert quote("C", 15.01) == 1100 + 16 * 175 + 500


def test_quote_accepts_weight_limit():
    assert quote("A", 30) == 500 + 30 * 80 + 500


def test_quote_zone_c_18kg_exact_cents():
    assert quote("C", 18) == 4750


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("C", 16)]) == quote("A", 1) + quote("C", 16)


def test_quote_rejects_invalid_zone_and_weights():
    for zone, weight in (("D", 1), ("A", -0.1), ("A", 30.01)):
        try:
            quote(zone, weight)
        except ValueError:
            continue
        raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")
