from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.01) == 1275


def test_zone_c_18_kg_quote():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_starts_above_15_kg():
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_is_heavy_uses_rounded_weight_and_rate_card_threshold():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True


def test_quote_accepts_maximum_and_rejects_over_maximum():
    assert quote("A", 30) == 3400
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight above maximum should be rejected")


def test_quote_rejects_nonpositive_weight():
    for weight in (0, -1):
        try:
            quote("A", weight)
        except ValueError:
            pass
        else:
            raise AssertionError("nonpositive weight should be rejected")


def test_quote_rejects_unknown_zone():
    try:
        quote("D", 1)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown zone should be rejected")


def test_quote_many_sums_parcel_quotes():
    assert quote_many([("A", 1), ("C", 0.01), ("B", 15.01)]) == 4815
    assert quote_many([]) == 0
