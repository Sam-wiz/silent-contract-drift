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
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0)) == []


def test_validate_accepts_boundaries():
    assert validate_order(Order("o1", "ABCDEF", 1, "NA", 0)) == []  # sku min len, qty min
    assert validate_order(Order("o2", "A" * 16, 250, "LATAM", 2)) == []  # sku max len, qty max


def test_validate_sku_length():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 chars
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # 17 chars
    assert validate_order(Order("o", "", 1, "NA"))


def test_validate_quantity_range():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", -1, "NA"))


def test_max_quantity():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_validate_quantity_type():
    assert validate_order(Order("o", "ABC123", True, "NA"))  # bool is not an integer here
    assert validate_order(Order("o", "ABC123", 2.0, "NA"))
    assert validate_order(Order("o", "ABC123", "2", "NA"))


def test_validate_region():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    assert validate_order(Order("o", "ABC123", 1, "na"))  # case-sensitive, as in the DB
    assert validate_order(Order("o", "ABC123", 1, "MARS"))
    assert validate_order(Order("o", "ABC123", 1, ""))


def test_validate_priority():
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))
    assert validate_order(Order("o", "ABC123", 1, "NA", True))


def test_validate_missing_fields():
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", "ABC123", None, "NA"))
    assert validate_order(Order("o", "ABC123", 1, None))
    assert validate_order(Order("o", "ABC123", 1, "NA", None))


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o", "ABC123", max_quantity(), "NA")
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = Order("s", "ABC123", 5, "EU", 2)
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_over_limit():
    pieces = split_bulk(Order("o", "ABC123", 600, "LATAM", 1))
    assert [p.id for p in pieces] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 1 for p in pieces)
    assert sum(p.quantity for p in pieces) == 600
    assert all(validate_order(p) == [] for p in pieces)


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_boundary():
    pieces = split_bulk(Order("o", "ABC123", max_quantity() + 1, "NA"))
    assert [p.quantity for p in pieces] == [250, 1]
    assert all(validate_order(p) == [] for p in pieces)


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = Order("o", "ABC123", "999", "NA")
    result = split_bulk(order)
    assert result == [order] and validate_order(order)


def test_validate_reports_every_problem():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_agrees_with_database():
    """The app and the real schema must agree on every case."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    cases = [
        ("ABCDEF", 1, "NA", 0),
        ("A" * 16, 250, "LATAM", 2),
        ("ABCDE", 1, "NA", 0),
        ("A" * 17, 1, "NA", 0),
        ("ABC123", 0, "NA", 0),
        ("ABC123", 251, "NA", 0),
        ("ABC123", 1, "na", 0),
        ("ABC123", 1, "MARS", 0),
        ("ABC123", 1, "LATAM", 0),
        ("ABC123", 1, "EU", 3),
        ("ABC123", 1, "EU", -1),
        ("ABC123", 1, "EU", 1),
        ("ABC123", 1, "EU", 2),
    ]
    for i, (sku, qty, region, priority) in enumerate(cases):
        app_ok = not validate_order(Order(f"o{i}", sku, qty, region, priority))
        try:
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (f"o{i}", sku, qty, region, priority),
            )
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        assert app_ok == db_ok, f"mismatch for {(sku, qty, region, priority)}: app={app_ok} db={db_ok}"
    conn.close()
