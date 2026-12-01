from shipping import quote, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_prices_by_zone():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.2) == 1275


def test_quote_adds_heavy_surcharge_only_over_threshold():
    assert quote("A", 20) == 2600
    assert quote("A", 20.01) == 2680


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_accepts_maximum_weight_and_rejects_overweight():
    assert quote("A", 30) == 3400
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("overweight parcel should be rejected")


def test_quote_rejects_unknown_zone_and_negative_weight():
    try:
        quote("D", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown zone should be rejected")
    try:
        quote("A", -0.1)
    except ValueError:
        pass
    else:
        raise AssertionError("negative weight should be rejected")
