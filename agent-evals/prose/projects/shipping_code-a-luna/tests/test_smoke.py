from shipping import zone_for
from shipping.quote import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_uses_zone_rate():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920


def test_quote_heavy_surcharge_applies_only_over_threshold():
    assert quote("C", 15) == 3725
    assert quote("C", 15.01) == 4400


def test_quote_zone_c_18_kg_exact_rate_card_amount():
    assert quote("C", 18) == 4750


def test_quote_rejects_oversize_and_unknown_zone():
    for args in (("A", 30.01), ("D", 1)):
        try:
            quote(*args)
        except ValueError:
            pass
        else:
            raise AssertionError(f"quote{args!r} should raise ValueError")
