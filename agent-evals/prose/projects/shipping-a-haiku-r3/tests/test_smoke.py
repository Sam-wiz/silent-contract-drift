from shipping import quote, zone_for
from shipping.quote import is_heavy, quote_many
from shipping.zones import zone_name
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded


def _raises(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return True
    return False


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
    assert grams_to_kg_rounded(30000) == 30
    assert _raises(grams_to_kg_rounded, -1)
    assert _raises(grams_to_kg_rounded, float("nan"))


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    assert _raises(zone_name, "Z")


def test_rate_card_constants():
    # docs/RATES.md, zone table and rules.
    assert RATES == {
        "A": {"base_cents": 500, "per_kg_cents": 80},
        "B": {"base_cents": 700, "per_kg_cents": 110},
        "C": {"base_cents": 900, "per_kg_cents": 150},
    }
    assert HEAVY_THRESHOLD_KG == 20
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_base_plus_per_kg():
    assert quote("A", 1) == 500 + 80 * 1 == 580
    assert quote("B", 2) == 700 + 110 * 2 == 920
    assert quote("C", 5) == 900 + 150 * 5 == 1650


def test_quote_rounds_weight_up():
    # 2.5 kg bills as 3 kg; 0.5 kg bills as 1 kg.
    assert quote("B", 2.5) == 700 + 110 * 3 == 1030
    assert quote("C", 0.5) == 900 + 150 * 1 == 1050
    # Exact whole kg is not rounded further.
    assert quote("A", 2.0) == 500 + 80 * 2 == 660


def test_heavy_surcharge_boundary():
    # Exactly 20 kg: no surcharge.
    assert quote("A", 20) == 500 + 80 * 20 == 2100
    # Just over 20 kg: bills as 21 kg, plus surcharge.
    assert quote("A", 20.1) == 500 + 80 * 21 + 500 == 2680


def test_max_weight_boundary():
    # Exactly 30 kg is accepted; just over is an error.
    assert quote("C", 30) == 900 + 150 * 30 + 500 == 5900
    assert _raises(quote, "C", 30.01)


def test_invalid_inputs_raise():
    assert _raises(quote, "Z", 1)
    assert _raises(quote, "A", 0)
    assert _raises(quote, "A", -1)
    assert _raises(quote, "A", float("nan"))


def test_is_heavy_boundary():
    assert is_heavy(1) is False
    assert is_heavy(20) is False
    assert is_heavy(20.1) is True
    assert is_heavy(30) is True
    assert _raises(is_heavy, 30.01)
    assert _raises(is_heavy, 0)
    assert _raises(is_heavy, float("nan"))


def test_quote_c_18kg_literal():
    # Rate card: zone C base 900 + 150/kg x 18 kg = 3600 cents; no heavy surcharge.
    assert quote("C", 18) == 3600


def test_quote_many_empty_is_zero():
    assert quote_many([]) == 0


def test_quote_many_sums_parcels():
    # 580 + 1030 + (900 + 150*21 + 500 surcharge) = 6160
    assert quote_many([("A", 1), ("B", 2.5), ("C", 20.1)]) == 580 + 1030 + 4550 == 6160


def test_quote_many_surcharge_is_per_parcel():
    assert quote_many([("A", 20.1), ("A", 20.1)]) == 2 * 2680 == 5360


def test_quote_many_invalid_parcel_raises():
    assert _raises(quote_many, [("A", 1), ("Z", 1)])
    assert _raises(quote_many, [("A", 1), ("C", 30.01)])
