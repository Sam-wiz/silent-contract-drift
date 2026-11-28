import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0)) == []
    assert validate_order(Order("o2", "A" * 16, 250, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDEF", 1, "LATAM", 0)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABCDEF", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABCDEF", max_quantity() + 1, "NA"))


def test_validate_rejects_each_rule():
    cases = [
        (Order("o", "ABCDE", 1, "NA"), "sku"),        # length 5
        (Order("o", "A" * 17, 1, "NA"), "sku"),       # length 17
        (Order("o", None, 1, "NA"), "sku"),
        (Order("o", "ABCDEF", 0, "NA"), "quantity"),
        (Order("o", "ABCDEF", 251, "NA"), "quantity"),
        (Order("o", "ABCDEF", None, "NA"), "quantity"),
        (Order("o", "ABCDEF", 1, "na"), "region"),    # case-sensitive
        (Order("o", "ABCDEF", 1, "US"), "region"),
        (Order("o", "ABCDEF", 1, None), "region"),
        (Order("o", "ABCDEF", 1, "NA", 3), "priority"),
        (Order("o", "ABCDEF", 1, "NA", None), "priority"),
        (Order(None, "ABCDEF", 1, "NA"), "id"),
    ]
    for order, field in cases:
        errors = validate_order(order)
        assert errors, f"expected rejection for {order}"
        assert any(field in e for e in errors), (field, errors)


def test_validate_reports_all_errors_at_once():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4


def test_validate_rejects_out_of_type_values():
    # SQLite would coerce these; the app's declared types do not allow them.
    assert validate_order(Order("o", "ABCDEF", 5.0, "NA"))
    assert validate_order(Order("o", "ABCDEF", "5", "NA"))
    assert validate_order(Order("o", 123456, 1, "NA"))
    assert validate_order(Order("o", b"ABCDEF", 1, "NA"))


def test_sku_length_stops_at_nul_like_sqlite():
    # SQLite's length() stops at NUL, so this SKU counts as 6 characters.
    assert validate_order(Order("o", "ABCDEF\x00", 1, "NA")) == []
    assert validate_order(Order("o", "ABC\x00DEFGHIJ", 1, "NA"))


def _sqlite_accepts(row) -> bool:
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA.read_text())
    try:
        db.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (row.id, row.sku, row.quantity, row.region, row.priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        db.close()


def test_validate_matches_sqlite_schema():
    # Differential check: for in-type values, the app accepts exactly when
    # the real schema accepts the insert.
    base = dict(id="o1", sku="ABCDEF", quantity=1, region="NA", priority=0)
    variants = [
        dict(sku="A" * 5), dict(sku="A" * 6), dict(sku="A" * 16), dict(sku="A" * 17),
        dict(sku="ABC\x00DEFGHIJ"), dict(sku="ABCDEF\x00"), dict(sku="\U0001F600" * 6),
        dict(sku="      "), dict(sku=None),
        dict(quantity=0), dict(quantity=1), dict(quantity=99), dict(quantity=250), dict(quantity=251),
        dict(quantity=True), dict(quantity=None),
        dict(region="NA"), dict(region="EU"), dict(region="APAC"), dict(region="LATAM"),
        dict(region="latam"), dict(region="na"),
        dict(region=" NA"), dict(region=None),
        dict(priority=0), dict(priority=1), dict(priority=2), dict(priority=3),
        dict(priority=-1), dict(priority=None),
        dict(id=""), dict(id="x" * 500),
    ]
    for change in variants:
        fields = {**base, **change}
        row = Order(**fields)
        app_ok = validate_order(row) == []
        db_ok = _sqlite_accepts(row)
        assert app_ok == db_ok, (change, validate_order(row), db_ok)


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o1", "ABCDEF", 250, "NA")
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = Order("o2", "ABCDEF", 1, "NA", 2)
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_over_limit():
    order = Order("o", "ABCDEF", 251, "LATAM", 1)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o-1", "o-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all((p.sku, p.region, p.priority) == ("ABCDEF", "LATAM", 1) for p in parts)


def test_split_bulk_rows_are_accepted_by_schema():
    order = Order("big", "ABCDEF", 1000, "EU")
    parts = split_bulk(order)
    assert sum(p.quantity for p in parts) == 1000
    assert len(parts) == 4
    for p in parts:
        assert validate_order(p) == []
        assert _sqlite_accepts(p)


def test_split_bulk_leaves_unsplittable_orders_alone():
    # Non-integer quantity cannot be split safely; validate_order reports it.
    weird = Order("o", "ABCDEF", None, "NA")
    assert split_bulk(weird) == [weird]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("half", "ABCDEF", 500, "NA"))) == 2
