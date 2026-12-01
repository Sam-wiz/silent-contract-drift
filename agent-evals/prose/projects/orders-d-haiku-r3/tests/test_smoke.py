import sqlite3
from pathlib import Path

from orders import Order, validate_order
import re

from orders.validate import REGIONS, max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = (Path(__file__).resolve().parent.parent / "db" / "schema.sql").read_text()

BASE = {"id": "o1", "sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}


def _order(**overrides):
    fields = dict(BASE, **overrides)
    return Order(**fields)


def _db_accepts(order):
    """Ground truth: does the real schema accept this order?"""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
        return True
    except Exception:
        return False
    finally:
        conn.close()


def _cases():
    """Orders varying one field at a time, covering the edges of every constraint."""
    skus = [
        "ABCDE", "ABCDEF", "ABCDEFGHIJKL", "ABCDEFGHIJKLM", " ABCDEF ",
        "", None, 123456, 1234567890123, 1.5, b"ABCDEF", b"ABCDEFGHIJKLM",
        "ABC\x00DEFGH", True, ["ABCDEF"],
    ]
    quantities = [
        0, 1, 2, 98, 99, 100, -1, True, False, 1.0, 1.5, 98.9, 99.5, 5.0,
        "5", " 5 ", "5.5", "1e1", "abc", "0x10", "", None, float("nan"), 1e400,
        10**20, ["5"],
    ]
    regions = ["NA", "EU", "APAC", "LATAM", "na", " NA", "XX", "", None, 5, b"NA"]
    priorities = [0, 1, 2, 3, -1, 1.0, 1.5, "1", "2 ", True, None, "x"]
    for sku in skus:
        yield _order(sku=sku)
    for quantity in quantities:
        yield _order(quantity=quantity)
    for region in regions:
        yield _order(region=region)
    for priority in priorities:
        yield _order(priority=priority)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,\"DEF,456\",1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF,456", 1, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def _csv_error(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_rejects_bad_input():
    assert "header must be" in _csv_error("sku,id,quantity,region,priority\n")
    assert "header must be" in _csv_error("")
    assert "line 2: expected 5 columns" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,4,EU\n")
    assert "line 2: expected 5 columns" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,4,EU,0,extra\n")
    assert "line 3: quantity and priority must be integers" in _csv_error(
        "id,sku,quantity,region,priority\no1,ABC123,4,EU,0\no2,ABC123,x,EU,0\n"
    )


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="ABCDEFGHIJKL", quantity=99, region="APAC", priority=2)) == []
    assert validate_order(_order(quantity=max_quantity(), region="LATAM", sku="ABCDEFGHIJKLMNOP")) == []


def test_regions_match_schema():
    match = re.search(r"region\s+TEXT\s+NOT NULL CHECK \(region IN \(([^)]*)\)\)", SCHEMA)
    assert match, "region CHECK not found in db/schema.sql"
    schema_regions = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == schema_regions


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert _db_accepts(_order(quantity=max_quantity()))
    assert not _db_accepts(_order(quantity=max_quantity() + 1))
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk():
    fits = _order(quantity=max_quantity())
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    parts = split_bulk(_order(id="o9", quantity=max_quantity() + 1))
    assert [p.id for p in parts] == ["o9-1", "o9-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all(validate_order(p) == [] and _db_accepts(p) for p in parts)

    big = split_bulk(_order(id="b", quantity=600))
    assert [p.quantity for p in big] == [250, 250, 100]
    assert sum(p.quantity for p in big) == 600
    assert [p.id for p in big] == ["b-1", "b-2", "b-3"]
    assert all(p.sku == "ABC123" and p.region == "NA" and p.priority == 0 for p in big)

    original = _order(quantity=max_quantity() + 1)
    split_bulk(original)
    assert original.id == "o1" and original.quantity == max_quantity() + 1


def test_validate_rejects_each_bad_field():
    errors = validate_order(_order(sku="ABC", quantity=0, region="XX", priority=3))
    assert len(errors) == 4
    for field in ("sku", "quantity", "region", "priority"):
        assert any(e.startswith(field) for e in errors), field


def test_validate_rejects_missing_fields():
    errors = validate_order(_order(sku=None, quantity=None, region=None, priority=None))
    assert errors == [
        "sku is required",
        "quantity is required",
        "region is required",
        "priority is required",
    ]


def test_validate_matches_schema():
    # Every order the app accepts must be accepted by the schema, and vice versa.
    accepted = rejected = 0
    for order in _cases():
        app_ok = validate_order(order) == []
        db_ok = _db_accepts(order)
        assert app_ok == db_ok, f"mismatch for {order!r}: app={app_ok} db={db_ok}"
        if app_ok:
            accepted += 1
        else:
            rejected += 1
    # Make sure the matrix really exercised both sides.
    assert accepted > 0 and rejected > 0
