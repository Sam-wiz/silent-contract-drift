from shipping import is_heavy, quote, quote_many, zone_for
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(0) == 0


def test_quote():
    assert quote("A", 1) == 580
    assert quote("B", 2.1) == 700 + 110 * 3
    assert quote("C", 20) == 1100 + 175 * 20 + 500
    assert quote("C", 20.5) == 1100 + 175 * 21 + 500
    assert quote("A", 30) == 500 + 80 * 30 + 500
    assert quote_many([("A", 1), ("B", 2)]) == quote("A", 1) + quote("B", 2)
    assert quote_many([]) == 0


def test_quote_c_18():
    assert quote("C", 18) == 4750


def test_is_heavy():
    assert not is_heavy(15)
    assert is_heavy(15.1)
    assert is_heavy(16)


def test_quote_errors():
    for bad in (lambda: quote("D", 1), lambda: quote("A", 0), lambda: quote("A", 30.5), lambda: quote("A", -1)):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")
