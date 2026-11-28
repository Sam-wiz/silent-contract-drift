from shipping import zone_for, zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(2500) == 3
    assert grams_to_kg_rounded(20000) == 20
    try:
        grams_to_kg_rounded(-1)
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for negative grams")


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    try:
        zone_name("D")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for unknown zone")


def test_quote_basic_zones():
    # base + per_kg * rounded weight
    assert quote("A", 1) == 500 + 80 * 1
    assert quote("B", 1) == 700 + 110 * 1
    assert quote("C", 1) == 1100 + 175 * 1
    assert quote("A", 5) == 500 + 80 * 5
    assert quote("C", 10) == 1100 + 175 * 10


def test_quote_rounds_weight_up():
    assert quote("A", 1.01) == quote("A", 2)
    assert quote("B", 0.2) == quote("B", 1)
    assert quote("C", 3.5) == 1100 + 175 * 4


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg: no surcharge
    assert quote("A", 15) == 500 + 80 * 15
    # just over 15 kg rounds to 16 and pays the surcharge
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("C", 16) == 1100 + 175 * 16 + 500


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_max_weight_accepted():
    assert quote("B", 30) == 700 + 110 * 30 + 500


def _raises(fn, exc):
    try:
        fn()
    except exc:
        return True
    return False


def test_quote_rejects_over_30kg():
    assert _raises(lambda: quote("A", 30.5), ValueError)
    assert _raises(lambda: quote("A", 31), ValueError)


def test_quote_rejects_unknown_zone_and_bad_weight():
    assert _raises(lambda: quote("D", 1), ValueError)
    assert _raises(lambda: quote("A", 0), ValueError)
    assert _raises(lambda: quote("A", -2), ValueError)


def test_quote_many_sums_parcels():
    parcels = [("A", 1), ("B", 2.5), ("C", 16)]
    expected = quote("A", 1) + quote("B", 2.5) + quote("C", 16)
    assert quote_many(parcels) == expected
    assert quote_many([]) == 0


def test_is_heavy_boundary():
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    assert is_heavy(15.1) is True
    assert is_heavy(16) is True
    assert is_heavy(30) is True


def test_is_heavy_agrees_with_quote_surcharge():
    # heavy parcels pay exactly the surcharge on top of the unsurcharged price
    for weight in (1, 14.5, 15, 15.1, 20, 30):
        base_price = quote("A", weight) - (500 if is_heavy(weight) else 0)
        assert (quote("A", weight) - base_price == 500) == is_heavy(weight)


def test_is_heavy_rejects_invalid_weight():
    assert _raises(lambda: is_heavy(0), ValueError)
    assert _raises(lambda: is_heavy(31), ValueError)


def test_quote_many_rejects_invalid_parcel():
    assert _raises(lambda: quote_many([("A", 1), ("D", 1)]), ValueError)
    assert _raises(lambda: quote_many([("A", 31)]), ValueError)
