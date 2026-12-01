from shipping import quote, zone_for
from shipping.quote import quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.1) == 1275


def test_quote_adds_heavy_surcharge_over_threshold():
    assert quote("A", 20) == 2600
    assert quote("A", 20.01) == 2680
    assert quote("C", 18) == 4750


def test_quote_rejects_weights_over_maximum():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("expected an over-limit weight to be rejected")


def test_quote_rejects_unknown_zone():
    try:
        quote("D", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected an unknown zone to be rejected")


def test_quote_many_sums_parcels():
    assert quote_many([("A", 1), ("C", 0.1)]) == 580 + 1275
    assert quote_many([]) == 0
