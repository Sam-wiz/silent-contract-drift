import itertools
import re
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import REGIONS, max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(sku="ABC123", quantity=1, region="NA", priority=0):
    return Order("o1", sku, quantity, region, priority)


def _db_accepts(sku, quantity, region, priority):
    """Ground truth: does the real schema accept this row?"""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA_PATH.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o1", sku, quantity, region, priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_sku_length_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku="")) != []


def test_validate_quantity_boundaries():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-5))


def test_validate_rejects_bool_quantity_and_priority():
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(priority=False))


def test_validate_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "Eu", "US", "", "APAC ", "latam", None):
        assert validate_order(_order(region=region)), region


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3, None):
        assert validate_order(_order(priority=priority)), priority


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="x", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_missing_fields_are_errors():
    assert validate_order(_order(sku=None))
    assert validate_order(_order(quantity=None))


def test_validate_matches_database_schema():
    skus = ["", "A" * 5, "A" * 6, "A" * 12, "A" * 13, "é" * 6]
    quantities = [0, 1, 50, 250, 251, -1]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "XX", ""]
    priorities = [-1, 0, 1, 2, 3]
    for sku, qty, region, prio in itertools.product(skus, quantities, regions, priorities):
        app_ok = validate_order(_order(sku, qty, region, prio)) == []
        db_ok = _db_accepts(sku, qty, region, prio)
        assert app_ok == db_ok, (sku, qty, region, prio, app_ok, db_ok)


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,DEF456,1,NA,\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF456", 1, "NA", 0),
    ]


def test_orders_from_csv_rejects_bad_header():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,4,EU\n")
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for bad header")


def test_orders_from_csv_rejects_non_integer_quantity():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,four,EU,0\n")
    except ValueError as exc:
        assert "line 2" in str(exc)
    else:
        raise AssertionError("expected ValueError for non-integer quantity")


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(order)[0] is order


def test_split_bulk_splits_into_accepted_rows():
    order = Order("big", "ABC123", 600, "LATAM", 2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert sum(p.quantity for p in parts) == 600
    assert all(validate_order(p) == [] for p in parts)
    assert all(_db_accepts(p.sku, p.quantity, p.region, p.priority) for p in parts)


def test_split_bulk_exact_multiple_has_no_remainder():
    parts = split_bulk(Order("b", "ABC123", 500, "NA", 0))
    assert [p.quantity for p in parts] == [250, 250]


def test_regions_match_schema():
    match = re.search(r"region\s+TEXT\s+NOT NULL CHECK \(region IN \(([^)]*)\)\)", SCHEMA_PATH.read_text())
    assert match, "region CHECK not found in schema"
    schema_regions = tuple(re.findall(r"'([^']+)'", match.group(1)))
    assert REGIONS == schema_regions


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("q500", "ABC123", 500, "NA", 0))) == 2
