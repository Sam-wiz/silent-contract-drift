from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


class _Raises:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, etype, value, tb):
        if etype is None:
            raise AssertionError(f"expected {self.exc.__name__}")
        return issubclass(etype, self.exc)


def raises(exc):
    return _Raises(exc)


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    with raises(ValueError):
        zone_name("Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    with raises(ValueError):
        grams_to_kg_rounded(-1)


def test_quote_base_plus_per_kg():
    # Rate card: A 500 + 80/kg, B 700 + 110/kg, C 1100 + 175/kg.
    assert quote("A", 1) == 580
    assert quote("B", 1) == 810
    assert quote("C", 1) == 1275


def test_quote_rounds_weight_up():
    # 1.01 kg bills as 2 kg: 500 + 80*2 = 660.
    assert quote("A", 1.01) == 660
    assert quote("A", 2) == 660
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge_above_15_kg():
    # 15 kg is not over the limit: 700 + 110*15 = 2350.
    assert quote("B", 15) == 2350
    # 15.01 kg bills as 16 kg: 700 + 110*16 + 500 = 2960.
    assert quote("B", 15.01) == 2960


def test_quote_max_weight_accepted_and_over_rejected():
    # 30 kg in zone C: 1100 + 175*30 + 500 = 6850.
    assert quote("C", 30) == 6850
    with raises(ValueError):
        quote("C", 30.01)


def test_is_heavy_matches_surcharge_boundary():
    assert is_heavy(15) is False
    assert is_heavy(15.01) is True
    assert is_heavy(1) is False
    assert is_heavy(30) is True
    # Same rules as quote(): invalid weights raise.
    with raises(ValueError):
        is_heavy(0)
    with raises(ValueError):
        is_heavy(30.01)


def test_quote_c_18kg_exact_cents():
    assert quote("C", 18) == 4750


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # 580 + 2350 + 1275 = 4205
    assert quote_many([("A", 1), ("B", 15), ("C", 1)]) == 4205


def test_quote_many_rejects_any_invalid_parcel():
    with raises(ValueError):
        quote_many([("A", 1), ("Z", 1)])
    with raises(ValueError):
        quote_many([("A", 1), ("C", 30.01)])


def test_quote_rejects_bad_input():
    with raises(ValueError):
        quote("Z", 1)
    with raises(ValueError):
        quote("A", 0)
    with raises(ValueError):
        quote("A", -1)
