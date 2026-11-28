import sqlite3
from dataclasses import replace
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validation_matches_schema():
    order = Order("o1", "ABC123", 1, "NA")
    variants = {
        "sku": ("ABCDE", "ABC123", "A" * 16, "A" * 17, "ABCDE\0F", None),
        "quantity": (0, 1, max_quantity(), max_quantity() + 1, None),
        "region": ("NA", "EU", "APAC", "LATAM", "na", "", None),
        "priority": (-1, 0, 1, 2, 3, None),
    }
    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    with sqlite3.connect(":memory:") as database:
        database.executescript(schema.read_text())
        for field, values in variants.items():
            for value in values:
                candidate = replace(order, **{field: value})
                try:
                    database.execute(
                        "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                        (candidate.id, candidate.sku, candidate.quantity,
                         candidate.region, candidate.priority),
                    )
                except sqlite3.IntegrityError:
                    accepted = False
                else:
                    accepted = True
                finally:
                    database.rollback()
                assert (validate_order(candidate) == []) == accepted, candidate


def test_validation_reports_each_invalid_field():
    errors = validate_order(Order("o1", "short", 0, "unknown", 3))
    assert len(errors) == 4
    for field in ("SKU", "Quantity", "Region", "Priority"):
        assert any(error.startswith(field) for error in errors)
