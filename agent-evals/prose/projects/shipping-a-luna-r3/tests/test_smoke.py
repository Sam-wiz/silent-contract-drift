from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates_and_rounding():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2) == 1200
    assert quote("C", 18) == 3600


def test_quote_heavy_surcharge():
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_rejects_over_limit():
    try:
        quote("C", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for parcels over 30 kg")
