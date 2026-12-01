from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.utils import fmt, grams_to_kg_rounded


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1          # any amount above 0 rounds up
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20000) == 20
    assert _raises(grams_to_kg_rounded, -1)


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


def test_quote_base_and_per_kg():
    assert quote("A", 1) == 580          # 500 + 80*1
    assert quote("B", 3) == 1030         # 700 + 110*3
    assert quote("C", 10) == 2850        # 1100 + 175*10


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580        # rounds to 1 kg
    assert quote("A", 1.01) == 660       # rounds to 2 kg: 500 + 160


def test_quote_heavy_surcharge_threshold():
    assert quote("A", 15) == 1700        # exactly 15 kg: no surcharge (500 + 1200)
    assert quote("A", 15.01) == 2280     # rounds to 16 kg: 500 + 1280 + 500


def test_quote_max_weight():
    assert quote("C", 30) == 6850        # 1100 + 5250 + 500 surcharge
    assert _raises(quote, "C", 30.5)


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750        # rate card: 1100 + 175*18 + 500 surcharge


def test_quote_rejects_bad_input():
    assert _raises(quote, "D", 1)        # unknown zone
    assert _raises(quote, "A", 0)        # non-positive weight
    assert _raises(quote, "A", -1)


def test_is_heavy():
    assert is_heavy(1) is False
    assert is_heavy(15) is False         # exactly 15 kg: not heavy
    assert is_heavy(15.01) is True       # rounds to 16 kg
    assert is_heavy(30) is True
    assert _raises(is_heavy, 30.5)       # rejected, same as quote()
    assert _raises(is_heavy, 0)


def test_quote_many_totals():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # 580 + 1030 + 2850
    assert quote_many([("A", 1), ("B", 3), ("C", 10)]) == 4460
    # each parcel priced independently, so a repeated pair counts twice
    assert quote_many([("A", 1), ("A", 1)]) == 1160


def test_quote_many_matches_quote_and_rejects_bad_parcels():
    parcels = [("A", 15.01), ("C", 30)]
    assert quote_many(parcels) == quote("A", 15.01) + quote("C", 30) == 2280 + 6850
    assert _raises(quote_many, [("A", 1), ("C", 30.5)])
    assert _raises(quote_many, [("D", 1)])
