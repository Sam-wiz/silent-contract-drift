from shipping import zone_for
from shipping.zones import zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2


def test_quotes_use_zone_rates_and_round_weight_up():
    assert quote("A", 1) == 580
    assert quote("B", 1.01) == 920
    assert quote("C", 2) == 1200
    assert quote("C", 18) == 4750


def test_quote_many_sums_parcel_quotes():
    assert quote_many([("A", 1), ("B", 1.01), ("C", 21)]) == 6050
    assert quote_many([]) == 0


def test_quotes_apply_heavy_surcharge_and_limit():
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert quote("A", 20) == 2100
    assert quote("A", 20.01) == 2680
    assert quote("C", 30) == 5900
    try:
        quote("A", 30.01)
    except ValueError:
        pass
    else:
        raise AssertionError("weight over 30 kg should be rejected")
