from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"


def test_fmt():
    assert fmt(1234) == "$12.34"
    assert grams_to_kg_rounded(2000) == 2
    assert grams_to_kg_rounded(2001) == 3
    assert grams_to_kg_rounded(0) == 0


def test_quote():
    assert quote("A", 1) == 580       # 500 + 1*80
    assert quote("B", 3) == 1030      # 700 + 3*110
    assert quote("C", 0.5) == 1050    # weight rounds up to 1 kg
    assert quote("C", 18) == 3600     # 900 + 18*150
    assert quote("A", 20) == 2100     # exactly 20 kg: no surcharge
    assert quote("A", 20.5) == 2680   # 21 kg + heavy surcharge
    try:
        quote("C", 30.1)
    except ValueError:
        pass
    else:
        raise AssertionError("over 30 kg must raise ValueError")
    assert quote_many([("A", 1), ("B", 3)]) == 1610
    assert quote_many([]) == 0
    assert not is_heavy(20)
    assert is_heavy(20.5)
