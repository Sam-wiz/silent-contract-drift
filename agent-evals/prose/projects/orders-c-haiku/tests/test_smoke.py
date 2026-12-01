import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 2, "EU", 1)
    assert str(order) == "Order o1: 2 x ABC123 to EU (priority 1)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\n\no2,ABCDEF,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "ABCDEF", 5, "NA", 0),
    ]


def test_orders_from_csv_handles_bom_quoting_and_header_spacing():
    text = '﻿ id , sku,quantity,region,priority\n"o,3",ABC123, 4 ,NA,2\n'
    assert orders_from_csv(text) == [Order("o,3", "ABC123", 4, "NA", 2)]


def test_orders_from_csv_errors():
    header = "id,sku,quantity,region,priority\n"
    for text, fragment in [
        ("", "empty"),
        ("id,sku,quantity,region\n", "bad CSV header"),
        (header + "o1,ABC123,x,NA,0\n", "line 2: quantity must be an integer"),
        (header + "o1,ABC123,1,NA,high\n", "line 2: priority must be an integer"),
        (header + "o1,ABC123,1,NA\n", "line 2: expected 5 fields, got 4"),
    ]:
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert fragment in str(exc), str(exc)
        else:
            raise AssertionError(f"no ValueError for {text!r}")


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
    """Does the warehouse schema accept this order? SQLite is the oracle."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA_PATH.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()
    return True


def test_validate_order_accepts_valid_order():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="ABCDEFGHIJKL", quantity=99, region="APAC", priority=2)) == []


def test_validate_order_boundaries():
    assert validate_order(_order(sku="ABCDE")) != []
    assert validate_order(_order(sku="ABCDEF")) == []
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP")) == []
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ")) != []
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(priority=3)) != []
    assert validate_order(_order(region="na")) != []
    assert validate_order(_order(region="LATAM")) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    pieces = split_bulk(order)
    assert len(pieces) == 1 and pieces[0] is order


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_splits_evenly_with_suffixed_ids():
    pieces = split_bulk(_order(id="o9", sku="ABCDEFGH", region="LATAM", priority=2, quantity=251))
    assert [p.id for p in pieces] == ["o9-1", "o9-2"]
    assert [p.quantity for p in pieces] == [126, 125]
    assert all((p.sku, p.region, p.priority) == ("ABCDEFGH", "LATAM", 2) for p in pieces)


def test_split_bulk_pieces_are_accepted_by_database():
    for quantity in range(251, 1001):
        pieces = split_bulk(_order(quantity=quantity))
        assert len(pieces) == -(-quantity // max_quantity())
        assert sum(p.quantity for p in pieces) == quantity
        assert all(validate_order(p) == [] for p in pieces), quantity
    for quantity in (251, 500, 501, 1000):
        assert all(_db_accepts(p) for p in split_bulk(_order(quantity=quantity))), quantity


def test_split_bulk_float_and_text_quantities():
    pieces = split_bulk(_order(quantity=250.5))
    assert [p.quantity for p in pieces] == [125.25, 125.25]
    assert all(validate_order(p) == [] and _db_accepts(p) for p in pieces)
    assert [p.quantity for p in split_bulk(_order(quantity="300"))] == [150, 150]


def test_split_bulk_leaves_unsplittable_orders_alone():
    for quantity in (None, "abc", float("nan"), float("inf")):
        order = _order(quantity=quantity)
        pieces = split_bulk(order)
        assert len(pieces) == 1 and pieces[0] is order, quantity


def test_validate_order_reports_every_bad_field():
    errors = validate_order(_order(sku="x", quantity=0, region="MARS", priority=9))
    assert len(errors) == 4
    assert any(e.startswith("sku") for e in errors)
    assert any(e.startswith("quantity") for e in errors)
    assert any(e.startswith("region") for e in errors)
    assert any(e.startswith("priority") for e in errors)


def test_validate_order_reports_nulls_as_required():
    errors = validate_order(_order(sku=None, quantity=None, region=None, priority=None))
    assert errors == [
        "sku is required",
        "quantity is required",
        "region is required",
        "priority is required",
    ]


def test_validate_order_matches_schema_acceptance():
    # Each case varies one field; every verdict must match what SQLite decides.
    candidates = {
        "sku": ["ABC123", "ABCDE", "ABCDEF", "ABCDEFGHIJKL", "ABCDEFGHIJKLMNOP",
                "ABCDEFGHIJKLMNOPQ", "", "abc 123", 123456, 1234567, 1234567890123,
                123456.0, 1e15, True, 3.14, None, b"ABCDEF", b"ABCDEFGHIJKLMNOPQ"],
        "quantity": [0, 1, 2, 50, 99, 100, 250, 251, -1, 1.0, 5.5, 0.5, 99.0, 99.5, 250.5,
                     "5", " 5 ", "5.5", "1e1", "+5", "abc", "", "5 x", "0x10", None, True,
                     False, float("nan"), float("inf"), b"5"],
        "priority": [0, 1, 2, 3, -1, 1.0, 1.5, "1", "2 ", "1.0", True, False, None, "x",
                     float("nan")],
        "region": ["NA", "EU", "APAC", "LATAM", "latam", "na", "APAC ", "", "NA ", None, 1,
                   b"NA"],
        "id": ["x", "", None, 5],
    }
    mismatches = []
    for field, values in candidates.items():
        for value in values:
            order = _order(**{field: value})
            app_accepts = validate_order(order) == []
            if app_accepts != _db_accepts(order):
                mismatches.append(f"{field}={value!r}: app={app_accepts}")
    assert not mismatches, "\n".join(mismatches)
