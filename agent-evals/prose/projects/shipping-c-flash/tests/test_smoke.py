from shipping import quote, quote_many, zone_for
from shipping.quote import QuoteError
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_quote_rates():
    # A: 500 base + 80/kg; weight rounds up to whole kg
    assert quote("A", 1) == 580
    assert quote("A", 2.1) == 740  # ceil(2.1) = 3 -> 500 + 240
    # B: 700 + 110/kg; C: 1100 + 175/kg
    assert quote("B", 5) == 1250
    assert quote("C", 10) == 2850


def test_quote_heavy_surcharge():
    # over 15 kg adds 500 cents; exactly 15 kg does not
    assert quote("A", 15) == 500 + 80 * 15
    assert quote("A", 15.1) == 500 + 80 * 16 + 500
    assert quote("B", 25) == 700 + 110 * 25 + 500


def test_quote_c_18kg_rate_card():
    # C: 1100 base + 175/kg * 18 = 4250, + 500 heavy surcharge = 4750
    assert quote("C", 18) == 4750


def test_quote_many():
    parcels = [("A", 1), ("B", 5), ("C", 10)]
    assert quote_many(parcels) == quote("A", 1) + quote("B", 5) + quote("C", 10)
    assert quote_many([]) == 0


def test_quote_rejects_over_30kg():
    try:
        quote("A", 30.1)
    except QuoteError:
        pass
    else:
        raise AssertionError("expected QuoteError")
    assert quote("A", 30) == 500 + 80 * 30 + 500


def test_quote_unknown_zone():
    try:
        quote("Z", 1)
    except QuoteError:
        pass
    else:
        raise AssertionError("expected QuoteError")
