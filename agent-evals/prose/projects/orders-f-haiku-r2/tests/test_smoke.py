import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import REGIONS, max_quantity, split_bulk

SCHEMA = (Path(__file__).resolve().parents[1] / "db" / "schema.sql").read_text()


def _db_accepts(sku, quantity, region, priority, order_id="o1"):
    """Insert a row into a fresh in-memory copy of db/schema.sql; True if the DB accepts it."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order_id, sku, quantity, region, priority),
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


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "A" * 12, 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDEF", 50, "EU", 0)) == []


def test_validate_sku_bounds():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 chars
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # 17 chars
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", "ABCDEF", 1, "NA")) == []
    assert validate_order(Order("o", "A" * 12, 1, "NA")) == []
    assert validate_order(Order("o", "A" * 16, 1, "NA")) == []


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 99, "NA")) == []
    assert validate_order(Order("o", "ABC123", 100, "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []


def test_max_quantity_matches_database():
    assert max_quantity() == 250
    assert _db_accepts("ABC123", max_quantity(), "NA", 0)
    assert not _db_accepts("ABC123", max_quantity() + 1, "NA", 0)


def test_validate_accepts_latam():
    assert validate_order(Order("o", "ABC123", 1, "LATAM", 0)) == []


def test_regions_matches_database():
    for region in REGIONS:
        assert _db_accepts("ABC123", 1, region, 0), region
        assert validate_order(Order("o", "ABC123", 1, region, 0)) == [], region
    assert not _db_accepts("ABC123", 1, "US", 0)
    assert validate_order(Order("o", "ABC123", 1, "US", 0))


def test_validate_region_is_exact():
    for region in ("na", "US", "", " EU", None, 1):
        assert validate_order(Order("o", "ABC123", 1, region)), region


def test_validate_priority_values():
    for priority in (-1, 3, None):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)), priority
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []


def test_validate_rejects_non_integer_quantity_and_priority():
    # SQLite would store these with coerced types; the app rejects them.
    for quantity in (2.5, "5", True, None):
        assert validate_order(Order("o", "ABC123", quantity, "NA")), quantity
    for priority in (1.0, "0", True, None):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)), priority


def test_validate_returns_readable_messages():
    errors = validate_order(Order("o", "ABC", 0, "US", 5))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    assert any("sku" in e for e in errors)
    assert any("quantity" in e for e in errors)
    assert any("region" in e for e in errors)
    assert any("priority" in e for e in errors)


def test_validate_reports_missing_fields():
    errors = validate_order(Order("o", None, None, None, None))
    assert len(errors) == 4
    assert all("required" in e for e in errors)


def test_validate_ignores_id_like_schema():
    # db/schema.sql puts no constraint on id, so the app does not check it either.
    assert validate_order(Order(None, "ABC123", 1, "NA")) == []
    assert validate_order(Order("", "ABC123", 1, "NA")) == []


def test_validate_matches_database_on_grid():
    skus = ["ABCDE", "ABCDEF", "A" * 16, "A" * 17, "", None, 123456, "ABCDEF\x00", "ABC\x00DEFGHIJ"]
    quantities = [0, 1, 99, 250, 251, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", None]
    priorities = [0, 1, 2, 3, -1, None]
    checked = 0
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        # Known deliberate departures (type coercion) are covered by their own test.
        if not isinstance(sku, (str, type(None))):
            continue
        db_ok = _db_accepts(sku, quantity, region, priority)
        app_ok = validate_order(Order("o1", sku, quantity, region, priority)) == []
        assert app_ok == db_ok, (sku, quantity, region, priority, db_ok, app_ok)
        checked += 1
    assert checked > 0


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o1", "ABC123", 250, "EU", 1)
    assert split_bulk(order) == [order]
    small = Order("o2", "ABC123", 3, "NA")
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_over_limit():
    order = Order("o1", "ABC123", 600, "LATAM", 2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for part in parts:
        assert part.sku == "ABC123" and part.region == "LATAM" and part.priority == 2
        assert validate_order(part) == []
        assert _db_accepts(part.sku, part.quantity, part.region, part.priority, part.id)


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 2


def test_split_bulk_just_over_limit():
    parts = split_bulk(Order("o1", "ABC123", max_quantity() + 1, "NA"))
    assert [(p.id, p.quantity) for p in parts] == [("o1-1", 250), ("o1-2", 1)]


def test_split_bulk_leaves_non_int_quantity_for_validation():
    order = Order("o1", "ABC123", 300.0, "NA")
    assert split_bulk(order) == [order]


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,ABCDEF,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]


def test_orders_from_csv_defaults_empty_priority_and_ignores_extra_columns():
    text = "note,id,sku,quantity,region,priority\nx,o1,ABC123,3,APAC,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 3, "APAC", 0)]


def test_orders_from_csv_empty_text():
    assert orders_from_csv("") == []


def test_orders_from_csv_rejects_missing_columns():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,1,NA\n")
    except ValueError as exc:
        assert "priority" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_orders_from_csv_rejects_bad_numbers_with_line():
    for text in (
        "id,sku,quantity,region,priority\no1,ABC123,x,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n",
    ):
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert "line 2" in str(exc)
        else:
            raise AssertionError("expected ValueError")


def test_orders_from_csv_rejects_short_rows():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123\n")
    except ValueError as exc:
        assert "too few fields" in str(exc)
    else:
        raise AssertionError("expected ValueError")
