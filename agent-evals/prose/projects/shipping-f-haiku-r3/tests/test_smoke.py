from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def _raises_value_error(fn, *args):
    # Plain helper so check.py runs without pytest installed.
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise ValueError")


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
    assert grams_to_kg_rounded(2300) == 3
    _raises_value_error(grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises_value_error(zone_name, "D")


def test_quote_base_and_per_kg():
    # Zone A: 500 + 80 * 1 = 580
    assert quote("A", 1) == 580
    # Zone B: 700 + 110 * 5 = 1250
    assert quote("B", 5) == 1250
    # Zone C: 1100 + 175 * 2 = 1450
    assert quote("C", 2) == 1450


def test_quote_rounds_weight_up():
    # 2.3 kg -> 3 kg in zone A: 500 + 80 * 3 = 740
    assert quote("A", 2.3) == 740
    # 0.1 kg -> 1 kg in zone C: 1100 + 175 = 1275
    assert quote("C", 0.1) == 1275


def test_quote_heavy_surcharge_threshold():
    # Exactly 15 kg is not over 15: zone B 700 + 110 * 15 = 2350
    assert quote("B", 15) == 2350
    # 15.5 kg rounds to 16 and gets the surcharge: 700 + 110 * 16 + 500 = 2960
    assert quote("B", 15.5) == 2960
    # 21 kg, zone A: 500 + 80 * 21 + 500 = 2680
    assert quote("A", 21) == 2680


def test_quote_max_weight_accepted_and_rejected():
    # 30 kg is accepted, zone C: 1100 + 175 * 30 + 500 = 6850
    assert quote("C", 30) == 6850
    _raises_value_error(quote, "C", 30.1)
    _raises_value_error(quote, "A", 31)


def test_is_heavy_threshold():
    # Exactly 15 kg is not heavy; 15.5 kg rounds to 16 and is heavy.
    assert is_heavy(15) is False
    assert is_heavy(15.5) is True
    assert is_heavy(1) is False
    assert is_heavy(30) is True
    _raises_value_error(is_heavy, 0)
    _raises_value_error(is_heavy, 30.1)


def test_quote_c_18kg_matches_rate_card():
    # Zone C, 18 kg, heavy: 1100 + 175 * 18 + 500 = 4750 cents.
    assert quote("C", 18) == 4750


def test_quote_many_sums_quotes():
    assert quote_many([]) == 0
    # 580 (A, 1 kg) + 1250 (B, 5 kg) + 1450 (C, 2 kg) = 3280
    assert quote_many([("A", 1), ("B", 5), ("C", 2)]) == 3280
    # Each parcel gets its own surcharge: 2680 (A, 21 kg) + 2960 (B, 15.5 kg) = 5640
    assert quote_many([("A", 21), ("B", 15.5)]) == 5640


def test_quote_many_propagates_errors():
    _raises_value_error(quote_many, [("A", 1), ("D", 1)])
    _raises_value_error(quote_many, [("C", 31)])


def test_quote_rejects_bad_input():
    _raises_value_error(quote, "D", 1)
    _raises_value_error(quote, "A", 0)
    _raises_value_error(quote, "A", -1)
