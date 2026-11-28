from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rate_card_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 1100


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_rejects_overweight_parcels():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("expected parcels over MAX_KG to be rejected")


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750
