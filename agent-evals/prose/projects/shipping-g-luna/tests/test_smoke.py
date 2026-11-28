from shipping import zone_for
from shipping.quote import quote, quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == 660


def test_quote_zone_rates_and_surcharge():
    assert quote("B", 2) == 920
    assert quote("C", 20) == 5100
    assert quote("A", 20.1) == 2680
    assert quote("C", 18) == 4750


def test_quote_rejects_invalid_zone_and_weight():
    for zone, weight in (("D", 1), ("A", -1), ("A", 30.1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote({zone!r}, {weight!r}) should fail")


def test_quote_many():
    assert quote_many([("A", 1), ("B", 2)]) == 1500
    assert quote_many([]) == 0
