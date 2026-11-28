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


def test_quote_adds_heavy_surcharge_only_above_threshold():
    assert quote("C", 15) == 3725
    assert quote("C", 15.01) == 4400


def test_quote_zone_c_18kg_exact_cents():
    assert quote("C", 18) == 4750


def test_quote_many_sums_parcel_quotes():
    assert quote_many([("A", 1), ("B", 1.01)]) == 1500
    assert quote_many([]) == 0


def test_quote_rejects_over_maximum_weight():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        assert False, "overweight parcel should be rejected"


def test_quote_rejects_unknown_zone():
    try:
        quote("D", 1)
    except ValueError:
        pass
    else:
        assert False, "unknown zone should be rejected"
