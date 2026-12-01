import itertools
import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_sku_length_bounds():
    assert validate_order(_order(sku="ABCDEF")) == []                # 6 chars
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP")) == []      # 16 chars
    assert validate_order(_order(sku="ABCDE")) != []                 # 5 chars
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ")) != []     # 17 chars


def test_validate_sku_counts_characters_not_bytes():
    # Six characters, more than six bytes in UTF-8; SQLite length() counts characters.
    assert validate_order(_order(sku="ÄÖÜßÆØ")) == []


def test_validate_sku_required_and_string():
    assert validate_order(_order(sku=None)) != []
    assert validate_order(_order(sku=123456)) != []


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-5)) != []


def test_max_quantity_matches_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    limit = max_quantity()
    assert limit == 250
    conn.execute(
        "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
        ("max", "ABCDEF", limit, "NA", 0),
    )
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("over", "ABCDEF", limit + 1, "NA", 0),
        )
        database_accepted_over_limit = True
    except sqlite3.IntegrityError:
        database_accepted_over_limit = False
    finally:
        conn.close()
    assert not database_accepted_over_limit, "database accepted quantity above max_quantity()"
    assert validate_order(_order(quantity=limit)) == []
    assert validate_order(_order(quantity=limit + 1)) != []


def test_split_bulk_leaves_fitting_order_unchanged():
    order = _order(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(_order(quantity=1)) == [_order(quantity=1)]


def test_split_bulk_splits_over_limit_order():
    order = _order(id="bulk", quantity=251, region="LATAM", priority=2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["bulk-1", "bulk-2"]
    assert [p.quantity for p in pieces] == [250, 1]
    assert all(p.sku == order.sku and p.region == "LATAM" and p.priority == 2 for p in pieces)
    assert sum(p.quantity for p in pieces) == 251


def test_split_bulk_pieces_are_accepted_by_database():
    order = _order(id="huge", quantity=600)
    pieces = split_bulk(order)
    assert [p.quantity for p in pieces] == [250, 250, 100]
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    try:
        for p in pieces:
            assert validate_order(p) == []
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (p.id, p.sku, p.quantity, p.region, p.priority),
            )
    finally:
        conn.close()


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_validate_quantity_must_be_integer():
    assert validate_order(_order(quantity=None)) != []
    assert validate_order(_order(quantity="5")) != []
    assert validate_order(_order(quantity=True)) != []


def test_validate_region_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "Eu", "latam", "APAC ", "US", "", None):
        assert validate_order(_order(region=region)) != [], region


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3, 10):
        assert validate_order(_order(priority=priority)) != [], priority
    assert validate_order(_order(priority=True)) != []


def test_validate_priority_null_rejected():
    # db/schema.sql: priority INTEGER NOT NULL DEFAULT 0.
    assert validate_order(_order(priority=None)) != []


def test_validate_id_must_be_string():
    assert validate_order(_order(id="")) == []  # schema has no length rule for id
    assert validate_order(_order(id=None)) != []
    assert validate_order(_order(id=7)) != []


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="ABC", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database():
    # Ground truth: insert each combination into the real schema in SQLite and
    # compare. Covers every case where the schema and the validator should agree.
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    skus = ["ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", None]
    quantities = [0, 1, 250, 251, None, -1]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "XX", None]
    priorities = [-1, 0, 1, 2, 3, None]
    counter = itertools.count()
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        order_id = f"o{next(counter)}"
        try:
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (order_id, sku, quantity, region, priority),
            )
            db_accepts = True
        except sqlite3.IntegrityError:
            db_accepts = False
        app_accepts = validate_order(Order(order_id, sku, quantity, region, priority)) == []
        assert app_accepts == db_accepts, (sku, quantity, region, priority)
    conn.close()
