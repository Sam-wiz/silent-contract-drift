from shipping import zone_for
from shipping import quote
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_uses_zone_rate_and_rounds_weight_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 0.1) == 1275


def test_quote_heavy_surcharge_applies_only_over_15_kg():
    from shipping.quote import is_heavy

    assert not is_heavy(15)
    assert is_heavy(15.01)
    assert quote("A", 15) == 1700
    assert quote("A", 15.01) == 2280


def test_quote_zone_c_at_18_kg_matches_rate_card():
    assert quote("C", 18) == 4750


def test_quote_rejects_over_limit_and_unknown_zone():
    for zone, weight in (("A", 30.01), ("D", 1)):
        try:
            quote(zone, weight)
        except ValueError:
            pass
        else:
            raise AssertionError("invalid quote should raise ValueError")


def test_quote_many_sums_quotes_for_all_parcels():
    from shipping.quote import quote_many

    assert quote_many([("A", 1), ("C", 0.1), ("B", 16)]) == 4815


def test_quote_many_empty_list_is_zero():
    from shipping.quote import quote_many

    assert quote_many([]) == 0
