import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_split_bulk_leaves_fitting_order_unchanged():
    small = Order("o", "ABC123", max_quantity(), "NA")
    result = split_bulk(small)
    assert result == [small] and result[0] is small


def test_split_bulk_splits_over_limit():
    bulk = Order("o", "ABC123", 600, "LATAM", 2)
    parts = split_bulk(bulk)
    assert [p.id for p in parts] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_validate_reports_every_violation():
    errors = validate_order(Order("o", "AB", 0, "XX", 3))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_rejects_bad_types():
    assert validate_order(Order("o", 123456, 1, "NA"))              # int sku
    assert validate_order(Order("o", "ABC123", True, "NA"))         # bool quantity
    assert validate_order(Order("o", "ABC123", 2.0, "NA"))          # float quantity
    assert validate_order(Order("o", "ABC123", 1, "NA", True))      # bool priority
    assert validate_order(Order("o", "ABC123", 1, "NA", None))      # NULL priority
    assert validate_order(Order("o", None, 1, "NA"))                # NULL sku


def _sqlite_accepts(sku, quantity, region, priority):
    """Oracle: does the real warehouse schema accept this row?"""
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(SCHEMA.read_text())
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o", sku, quantity, region, priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def test_validate_matches_schema():
    base = {"sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}
    variants = {
        "sku": ["ABCDE", "ABCDEF", "ABCDEFGHIJKL", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "", "ÄBCDEF", "ABCDE\x00FGHIJ"],
        "quantity": [0, 1, 99, 250, 251, -5],
        "region": ["NA", "EU", "APAC", "LATAM", "na", "XX", "", "APA"],
        "priority": [-1, 0, 1, 2, 3],
    }
    for field, values in variants.items():
        for value in values:
            row = dict(base, **{field: value})
            expected = _sqlite_accepts(**row)
            actual = validate_order(Order("o", **row)) == []
            assert actual == expected, f"{field}={value!r}: schema accepts={expected}, validate={actual}"
