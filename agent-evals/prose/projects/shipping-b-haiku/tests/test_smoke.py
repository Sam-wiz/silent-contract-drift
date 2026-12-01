from shipping import zone_for, zone_name
from shipping.quote import is_heavy, quote, quote_many
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return
    raise AssertionError(f"{fn.__name__}{args} did not raise {exc.__name__}")


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    _raises(ValueError, zone_name, "Z")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1            # any partial kg rounds up
    assert grams_to_kg_rounded(1000) == 1         # exact kg unchanged
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21
    _raises(ValueError, grams_to_kg_rounded, -1)


# quote(): values worked out by hand from docs/RATES.md
def test_quote_base_and_rounding():
    assert quote("A", 1) == 500 + 80 * 1          # 580
    assert quote("A", 0.5) == 500 + 80 * 1        # rounds up to 1 kg
    assert quote("A", 1.01) == 500 + 80 * 2       # rounds up to 2 kg
    assert quote("B", 3) == 700 + 110 * 3         # 1030, whole kg unchanged
    assert quote("C", 2.2) == 1100 + 175 * 3      # 1625


def test_quote_zones():
    assert quote("B", 5) == 700 + 110 * 5         # 1250
    assert quote("C", 5) == 1100 + 175 * 5        # 1975


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15        # exactly 15 kg: no surcharge, 1700
    assert quote("A", 15.5) == 500 + 80 * 16 + 500  # over 15: surcharge, 2280
    assert quote("C", 21) == 1100 + 175 * 21 + 500  # 5275


def test_quote_c_18kg():
    assert quote("C", 18) == 4750                 # 1100 + 175*18 + 500 surcharge, per rate card


def test_quote_max_weight():
    assert quote("A", 30) == 500 + 80 * 30 + 500  # exactly 30 kg accepted: 3400
    _raises(ValueError, quote, "A", 30.01)


def test_quote_rejects_bad_input():
    _raises(ValueError, quote, "Z", 1)            # unknown zone
    _raises(ValueError, quote, "A", 0)            # non-positive weight
    _raises(ValueError, quote, "A", -2)
    _raises(ValueError, quote, "A", 31)


def test_is_heavy():
    assert not is_heavy(1)
    assert not is_heavy(15)            # exactly 15 kg: no surcharge
    assert is_heavy(15.01)
    assert is_heavy(30)
    # is_heavy agrees with whether quote() adds the surcharge
    assert quote("A", 15.5) - (500 + 80 * 16) == 500
    assert is_heavy(15.5)


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == quote("A", 1) == 580
    assert quote_many([("A", 1), ("B", 3), ("C", 2.2)]) == 580 + 1030 + 1625
    assert quote_many(iter([("A", 20.5), ("C", 21)])) == 2680 + 5275
    _raises(ValueError, quote_many, [("A", 1), ("Z", 1)])   # bad parcel fails the whole list
