from shipping import zone_for
from shipping.utils import fmt
from shipping import quote


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rate_and_round_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0) == 900


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 3600


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_weight_limit():
    assert quote("C", 30) == 5900
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight above 30 kg should be rejected")


def test_quote_rejects_unknown_zone_and_negative_weight():
    for args in (("D", 1), ("A", -0.1)):
        try:
            quote(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid quote should be rejected: {args}")
