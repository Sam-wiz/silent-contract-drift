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
    assert quote("C", 0) == 1100


def test_quote_zone_c_18kg():
    assert quote("C", 18) == 4750


def test_quote_heavy_surcharge_and_limit():
    assert quote("A", 20) == 2600
    assert quote("A", 20.01) == 2680
    assert quote("C", 30) == 6850
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weights over 30 kg must be rejected")


def test_quote_rejects_invalid_inputs():
    for zone, weight in (("D", 1), ("A", -1), ("A", float("inf")), ("A", float("nan"))):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {(zone, weight)!r}")
