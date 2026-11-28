from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert [zone_name(zone) for zone in ("A", "B", "C")] == ["Metro", "Regional", "Remote"]


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rounds_weight_up_and_uses_zone_rates():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2.5) == 1350


def test_quote_adds_surcharge_only_over_20_kg():
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680


def test_quote_rejects_weight_over_limit():
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over 30 kg should be rejected")


def test_quote_many_sums_individual_parcel_quotes():
    assert quote_many([("A", 1), ("B", 1.01), ("C", 2.5)]) == 2850


def test_zone_c_18kg_quote_matches_rate_card():
    assert quote("C", 18) == 4750
