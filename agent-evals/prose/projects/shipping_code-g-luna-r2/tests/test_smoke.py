from shipping import zone_for
from shipping import quote
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2.5) == 1625


def test_quote_heavy_surcharge_threshold():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_zone_c_18kg_exact_cents():
    assert quote("C", 18) == 4750


def test_quote_accepts_maximum_and_rejects_over_maximum():
    assert quote("B", 30) == 4500
    try:
        quote("B", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over MAX_KG should be rejected")


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("C", 2.5)]) == 2205
    assert quote_many([]) == 0
