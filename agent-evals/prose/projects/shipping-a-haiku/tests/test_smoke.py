from shipping import zone_for
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(zone_name, "D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError(f"expected ValueError for {args!r}")


def test_quote_base_and_rounding():
    # zone A: 500 + 80/kg. Weight rounds up to whole kg.
    assert quote("A", 1.0) == 580
    assert quote("A", 0.5) == 580  # rounds up to 1 kg
    assert quote("A", 1.2) == 660  # rounds up to 2 kg


def test_quote_c_18kg_literal():
    # rate card: zone C base 900 + 150/kg * 18 kg, no surcharge (not over 20 kg)
    assert quote("C", 18) == 3600


def test_quote_zone_rates():
    assert quote("B", 3) == 700 + 110 * 3  # 1030
    assert quote("C", 3) == 900 + 150 * 3  # 1350


def test_quote_heavy_threshold_is_exclusive():
    # exactly 20 kg: not over 20, no surcharge
    assert quote("C", 20) == 900 + 150 * 20  # 3900
    # just over 20 kg: rounds to 21, surcharge applies
    assert quote("B", 20.01) == 700 + 110 * 21 + 500  # 3510
    assert quote("A", 20.01) == 500 + 80 * 21 + 500  # 2680


def test_quote_max_weight_accepted_with_surcharge():
    # exactly 30 kg is accepted (not over 30) and carries the heavy surcharge
    assert quote("C", 30) == 900 + 150 * 30 + 500  # 5900


def test_is_heavy_threshold_is_exclusive():
    assert is_heavy(0.5) is False
    assert is_heavy(20) is False  # exactly 20 kg: no surcharge
    assert is_heavy(20.01) is True
    assert is_heavy(30) is True  # max accepted weight still carries it
    # consistency with quote(): the surcharge is charged exactly when is_heavy is True
    for w in (20, 20.01, 30):
        unsurcharged = 700 + 110 * int(-(-w // 1))  # zone B base + per-kg, no surcharge
        assert (quote("B", w) - unsurcharged == 500) is is_heavy(w)


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1.0)]) == 580
    # 580 (A, 1 kg) + 5900 (C, 30 kg incl. surcharge) = 6480
    assert quote_many([("A", 1.0), ("C", 30)]) == 580 + 5900
    _raises(quote_many, [("A", 1.0), ("D", 1)])  # bad parcel raises


def test_quote_rejects_bad_input():
    _raises(quote, "D", 1)  # unknown zone
    _raises(quote, "A", 0)  # non-positive
    _raises(quote, "A", -1)
    _raises(quote, "C", 30.01)  # over the limit
