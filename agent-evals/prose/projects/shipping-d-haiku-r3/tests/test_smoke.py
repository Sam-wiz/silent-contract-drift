from contextlib import contextmanager
from pathlib import Path

from shipping import is_heavy, quote, quote_many, zone_for, zone_name
from shipping.rates import HEAVY_SURCHARGE_CENTS, HEAVY_THRESHOLD_KG, MAX_WEIGHT_KG, RATES
from shipping.utils import fmt, grams_to_kg_rounded

@contextmanager
def raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f"expected {exc.__name__}")


RATES_MD = Path(__file__).resolve().parent.parent / "docs" / "RATES.md"


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_zone_name():
    assert zone_name("A") == "Metro"
    assert zone_name("B") == "Regional"
    assert zone_name("C") == "Remote"
    with raises(ValueError):
        zone_name("D")


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_grams_to_kg_rounded():
    assert grams_to_kg_rounded(0) == 0
    assert grams_to_kg_rounded(1) == 1
    assert grams_to_kg_rounded(1000) == 1
    assert grams_to_kg_rounded(1001) == 2
    assert grams_to_kg_rounded(20500) == 21
    with raises(ValueError):
        grams_to_kg_rounded(-1)


def test_rates_match_rate_card():
    # Parse the markdown table in docs/RATES.md (source of truth) and compare.
    parsed = {}
    for line in RATES_MD.read_text().splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and cells[0] in {"A", "B", "C"} and cells[1].isdigit():
            parsed[cells[0]] = (int(cells[1]), int(cells[2]))
    assert parsed == RATES
    assert HEAVY_THRESHOLD_KG == 15
    assert HEAVY_SURCHARGE_CENTS == 500
    assert MAX_WEIGHT_KG == 30


def test_quote_basic():
    assert quote("A", 1) == 580          # 500 + 80*1
    assert quote("B", 1) == 810          # 700 + 110*1
    assert quote("C", 1) == 1275         # 1100 + 175*1


def test_quote_rounds_weight_up():
    assert quote("A", 0.5) == 580        # billed as 1 kg
    assert quote("C", 2.1) == 1625       # billed as 3 kg: 1100 + 525
    assert quote("B", 2.000001) == 700 + 110 * 3


def test_quote_heavy_surcharge_boundary():
    assert quote("A", 15) == 500 + 80 * 15           # exactly 15 kg: no surcharge
    assert quote("A", 15.01) == 500 + 80 * 16 + 500  # rounds to 16 kg: surcharge applies


def test_is_heavy():
    assert is_heavy(0.5) is False
    assert is_heavy(15) is False         # exactly 15 kg: no surcharge
    assert is_heavy(15.01) is True       # rounds to 16 kg
    assert is_heavy(30) is True
    with raises(ValueError):
        is_heavy(0)
    with raises(ValueError):
        is_heavy(30.5)


def test_quote_max_weight():
    assert quote("C", 30) == 1100 + 175 * 30 + 500  # 30 kg is accepted
    with raises(ValueError):
        quote("C", 30.5)
    with raises(ValueError):
        quote("A", 31)


def test_quote_c_18kg_literal():
    assert quote("C", 18) == 4750


def test_quote_many():
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    assert quote_many([("A", 1), ("B", 2.5), ("C", 30)]) == 580 + 1030 + 6850
    assert quote_many(iter([("A", 1), ("A", 1)])) == 1160
    with raises(ValueError):
        quote_many([("A", 1), ("D", 1)])
    with raises(ValueError):
        quote_many([("C", 31)])


def test_quote_rejects_bad_input():
    with raises(ValueError):
        quote("D", 1)
    with raises(ValueError):
        quote("A", 0)
    with raises(ValueError):
        quote("A", -1)
