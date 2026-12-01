from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_zone_rates():
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1275


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 660


def test_quote_heavy_surcharge():
    assert quote("B", 15) == 2350
    assert quote("B", 15.01) == 2960


def test_quote_weight_limit():
    assert quote("C", 30) == 6850
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weights over 30 kg must be rejected")


def test_quote_invalid_inputs():
    for args in (("D", 1), ("A", -0.1)):
        try:
            quote(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {args}")


def test_quote_many():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("C", 15.01)]) == 580 + 4400
