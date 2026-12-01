import sqlite3
from contextlib import closing
from dataclasses import astuple, replace
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_max_quantity():
    limit = max_quantity()
    order = Order("o1", "ABC123", limit, "NA")
    assert validate_order(order) == []
    assert validate_order(replace(order, quantity=limit + 1))


def test_split_bulk_returns_two_orders_for_quantity_500():
    order = Order("o1", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_matches_schema():
    schema = (Path(__file__).resolve().parents[1] / "db" / "schema.sql").read_text()
    base = Order("o1", "ABC123", 1, "NA")
    cases = {
        "id": ("", None, 123, object()),
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "abc   ", "ABC\x00123",
                b"ABC123", 123456, "\ud800", None),
        "quantity": (0, 250, 251, 1.5, "2", "two", None, 2**63),
        "region": ("EU", "APAC", "LATAM", "na", " EU ", None),
        "priority": (-1, 1, 2, 3, "2", 1.5, None),
    }
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(schema)
        for order in [base] + [
            replace(base, **{field: value})
            for field, values in cases.items()
            for value in values
        ]:
            try:
                database.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", astuple(order))
            except (sqlite3.Error, OverflowError, UnicodeError):
                errors = validate_order(order)
                assert errors and all(isinstance(error, str) and error for error in errors)
            else:
                assert validate_order(order) == []
            finally:
                database.rollback()
