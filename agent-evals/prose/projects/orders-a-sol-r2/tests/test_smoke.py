from contextlib import closing
from pathlib import Path
import sqlite3

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_matches_schema():
    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    cases = [
        Order("o1", "ABC123", 1, "NA"),
        Order("", "ABCDEFGHIJKL", 99, "APAC", 2),
        Order(None, " ABC1 ", 1.5, "EU", 1),
        Order(42, b"ABC123", "2", "NA", "0"),
        Order("o1", "ABC123\0ignored", 1, "NA"),
        Order("o1", "ABCDE", 1, "NA"),
        Order("o1", "ABCDEFGHIJKLM", 1, "NA"),
        Order("o1", " ABC ", 1, "NA"),
        Order("o1", None, 1, "NA"),
        Order("o1", "ABC123", 0, "NA"),
        Order("o1", "ABC123", 100, "NA"),
        Order("o1", "ABC123", "many", "NA"),
        Order("o1", "ABC123", 1, "na"),
        Order("o1", "ABC123", 1, "NA", 3),
        Order("o1", "ABC123", 1, "NA", None),
        Order("o1", "ABC123", 2**63, "NA"),
    ]
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(schema.read_text(encoding="utf-8"))
        for order in cases:
            try:
                db.execute(
                    "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                    (order.id, order.sku, order.quantity, order.region, order.priority),
                )
            except (sqlite3.IntegrityError, OverflowError):
                accepted = False
            else:
                accepted = True
            finally:
                db.rollback()

            errors = validate_order(order)
            assert isinstance(errors, list)
            assert (errors == []) == accepted, (order, errors)
            assert all(isinstance(error, str) and error.strip() for error in errors)
