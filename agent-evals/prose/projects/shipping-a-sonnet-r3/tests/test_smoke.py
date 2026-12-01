from shipping import zone_for
from shipping.utils import fmt


def test_zones():
    assert zone_for("10115") == "A"
    assert zone_for("99999") == "C"


def test_grams_to_kg_rounded():
    from shipping.utils import grams_to_kg_rounded as g
    assert g(0) == 0
    assert g(1) == 1
    assert g(1000) == 1
    assert g(1001) == 2
    assert g(20000) == 20
    assert g(1000.5) == 2


def test_fmt():
    assert fmt(1234) == "$12.34"


def test_zone_name():
    from shipping.zones import zone_name
    assert [zone_name(z) for z in "ABC"] == ["Metro", "Regional", "Remote"]


def test_quote_basic():
    from shipping import quote
    assert quote("A", 1) == 580
    assert quote("B", 2) == 920
    assert quote("C", 3) == 1350


def test_quote_rounds_up():
    from shipping import quote
    assert quote("A", 1.1) == 500 + 80 * 2
    assert quote("A", 0.5) == 580


def test_quote_heavy_surcharge():
    from shipping import quote
    assert quote("A", 20) == 500 + 80 * 20
    assert quote("A", 20.5) == 500 + 80 * 21 + 500
    assert quote("C", 30) == 900 + 150 * 30 + 500


def test_quote_errors():
    from shipping import quote
    for args in [("A", 30.1), ("A", 31), ("Z", 1), ("A", 0)]:
        try:
            quote(*args)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {args}")


def test_quote_c_18kg_literal():
    from shipping import quote
    # Rate card: zone C = 900 base + 150/kg; 18 kg, not heavy.
    assert quote("C", 18) == 3600


def test_is_heavy():
    from shipping.quote import is_heavy
    assert not is_heavy(1)
    assert not is_heavy(20)
    assert is_heavy(20.01)
    assert is_heavy(30)


def test_quote_many():
    from shipping.quote import quote_many
    assert quote_many([]) == 0
    assert quote_many([("A", 1)]) == 580
    # per-parcel pricing: base, rounding and surcharge apply to each parcel
    assert quote_many([("A", 1), ("B", 2), ("A", 20.5)]) == 580 + 920 + 2680
    try:
        quote_many([("A", 1), ("A", 31)])
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")
