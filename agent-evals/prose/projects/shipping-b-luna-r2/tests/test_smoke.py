from shipping import zone_for
from shipping.utils import fmt
from shipping import quote


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quotes_round_up_and_apply_rates():
    assert quote("A", 1) == 580
    assert quote("B", 1.1) == 920
    assert quote("C", 2) == 1450


def test_quote_surcharge_and_limit():
    assert quote("A", 20) == 2600
    assert quote("A", 20.1) == 2680
    assert quote("A", 30) == 3400
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("over-limit quote should fail")


def test_zone_c_18kg_quote():
    assert quote("C", 18) == 4750
