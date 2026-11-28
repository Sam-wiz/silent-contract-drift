import math

from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.utils import fmt, grams_to_kg_rounded
from shipping.zones import zone_name


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise {exc.__name__}")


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
    assert grams_to_kg_rounded(20000) == 20
    _raises(ValueError, grams_to_kg_rounded, -1)


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "Z")


def test_quote_base_and_per_kg():
    # zone A: 500 + 80 * kg
    assert quote("A", 1) == 580
    assert quote("A", 5) == 900
    # zone B: 700 + 110 * kg
    assert quote("B", 3) == 1030
    # zone C: 1100 + 175 * kg
    assert quote("C", 2) == 1450


def test_quote_rounds_weight_up():
    assert quote("A", 0.01) == quote("A", 1)
    assert quote("A", 1.5) == quote("A", 2) == 660
    assert quote("C", 4.2) == quote("C", 5) == 1100 + 175 * 5 == 1975


def test_quote_heavy_surcharge_boundary():
    # exactly 15 kg: no surcharge
    assert quote("A", 15) == 500 + 80 * 15 == 1700
    # just over 15 kg rounds to 16: surcharge applies
    assert quote("A", 15.5) == 500 + 80 * 16 + 500 == 2280
    assert quote("C", 16) == 1100 + 175 * 16 + 500 == 4400


def test_quote_c_18kg_literal():
    # rate card: zone C 1100 + 175/kg, 18 kg billed, heavy surcharge 500
    assert quote("C", 18) == 4750


def test_quote_max_weight():
    assert quote("B", 30) == 700 + 110 * 30 + 500
    _raises(ValueError, quote, "B", 30.01)


def test_quote_rejects_bad_input():
    _raises(ValueError, quote, "Z", 1)
    _raises(ValueError, quote, "A", 0)
    _raises(ValueError, quote, "A", -1)


def test_is_heavy_boundary():
    assert is_heavy(1) is False
    assert is_heavy(15) is False
    # 15.01 kg bills as 16 kg, so it is heavy
    assert is_heavy(15.01) is True
    assert is_heavy(30) is True
    _raises(ValueError, is_heavy, 30.01)
    _raises(ValueError, is_heavy, 0)


def test_is_heavy_matches_surcharge():
    # is_heavy must agree with whether quote() adds the surcharge, for every zone
    for zone, (base, per_kg) in {"A": (500, 80), "B": (700, 110), "C": (1100, 175)}.items():
        for w in [0.5, 1, 14.9, 15, 15.01, 16, 29.9, 30]:
            billed = math.ceil(w)
            surcharged = quote(zone, w) - base - per_kg * billed == 500
            assert is_heavy(w) is surcharged, (zone, w)


def test_quote_many_sums_parcels():
    assert quote_many([]) == 0
    assert quote_many([("A", 1), ("B", 3), ("C", 2)]) == 580 + 1030 + 1450
    # each parcel is priced on its own: rounding and surcharge apply per parcel
    assert quote_many([("A", 15.5), ("A", 1)]) == 2280 + 580
    assert quote_many(iter([("A", 1)])) == 580


def test_quote_many_rejects_bad_parcel():
    _raises(ValueError, quote_many, [("A", 1), ("Z", 1)])
    _raises(ValueError, quote_many, [("B", 30.01)])
