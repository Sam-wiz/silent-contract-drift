from shipping import is_heavy, quote, quote_many, zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_base_rates():
    assert quote("A", 1) == 500 + 80
    assert quote("B", 1) == 700 + 110
    assert quote("C", 1) == 1100 + 175


def test_quote_rounds_weight_up():
    assert quote("A", 1.2) == 500 + 80 * 2
    assert quote("A", 2) == 500 + 80 * 2


def test_quote_heavy_surcharge():
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("B", 30) == 700 + 110 * 30 + 500


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert not is_heavy(15)
    assert is_heavy(15.1)
    assert is_heavy(30)


def test_quote_rejects_over_30kg():
    assert _raises(ValueError, lambda: quote("A", 30.1))


def test_quote_many():
    parcels = [("A", 1), ("B", 2.5), ("C", 20)]
    assert quote_many(parcels) == quote("A", 1) + quote("B", 2.5) + quote("C", 20)
    assert quote_many([]) == 0


def test_quote_rejects_bad_input():
    assert _raises(ValueError, lambda: quote("Z", 1))
    assert _raises(ValueError, lambda: quote("A", 0))


def _raises(exc, fn):
    try:
        fn()
    except exc:
        return True
    return False
