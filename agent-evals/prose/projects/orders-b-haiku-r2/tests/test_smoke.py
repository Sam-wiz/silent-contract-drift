import itertools
import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 1)
    assert str(order) == "Order o1: 4 x ABC123 (EU, priority 1)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=1)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _csv_error(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    raise AssertionError("expected ValueError")


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,1\no2,ABCDEF,2,NA,\n"
    orders = orders_from_csv(text)
    assert orders == [Order("o1", "ABC123", 4, "EU", 1), Order("o2", "ABCDEF", 2, "NA", 0)]


def test_orders_from_csv_any_column_order():
    text = "region,priority,sku,id,quantity\nAPAC,2,ABC123,o9,7\n"
    assert orders_from_csv(text) == [Order("o9", "ABC123", 7, "APAC", 2)]


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_input():
    assert "missing header" in _csv_error("")
    assert "header must be" in _csv_error("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert "header must be" in _csv_error("id,sku,quantity,region,priority,extra\n")
    assert "line 2" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,1.5,NA,0\n")
    assert "line 2" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n")
    assert "too few" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,1\n")
    assert "too many" in _csv_error("id,sku,quantity,region,priority\no1,ABC123,1,NA,0,x\n")


def test_validate_accepts_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0)) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_sku_length_bounds():
    assert validate_order(Order("o", "ABCDEF", 1, "NA")) == []
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOP", 1, "NA")) == []
    assert any("sku" in e for e in validate_order(Order("o", "ABCDE", 1, "NA")))
    assert any("sku" in e for e in validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA")))
    assert any("sku" in e for e in validate_order(Order("o", "", 1, "NA")))


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 250, "NA")) == []
    assert any("quantity" in e for e in validate_order(Order("o", "ABC123", 0, "NA")))
    assert any("quantity" in e for e in validate_order(Order("o", "ABC123", 251, "NA")))
    assert any("quantity" in e for e in validate_order(Order("o", "ABC123", -1, "NA")))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA")) != []


def test_split_bulk_leaves_fitting_order_unchanged():
    order = Order("o", "ABC123", 250, "NA", 1)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order


def test_split_bulk_splits_over_limit():
    order = Order("o", "ABC123", 600, "LATAM", 2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for part in parts:
        assert (part.sku, part.region, part.priority) == ("ABC123", "LATAM", 2)
        assert validate_order(part) == []
    # the input is not modified
    assert order == Order("o", "ABC123", 600, "LATAM", 2)


def test_split_bulk_one_over_limit():
    parts = split_bulk(Order("o", "ABC123", 251, "NA"))
    assert [(p.id, p.quantity) for p in parts] == [("o-1", 250), ("o-2", 1)]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_rejects_non_integer_quantity():
    try:
        split_bulk(Order("o", "ABC123", "300", "NA"))
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_validate_region_is_exact():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    for region in ("na", "latam", "US", "", " NA", "APAC ", "LATAM "):
        assert any("region" in e for e in validate_order(Order("o", "ABC123", 1, region)))


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []
    for priority in (-1, 3):
        assert any("priority" in e for e in validate_order(Order("o", "ABC123", 1, "NA", priority)))


def test_validate_reports_every_problem():
    errors = validate_order(Order("o", "ABC", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_rejects_missing_and_wrong_types():
    assert any("sku is required" in e for e in validate_order(Order("o", None, 1, "NA")))
    assert any("quantity is required" in e for e in validate_order(Order("o", "ABC123", None, "NA")))
    # bool is an int in Python but not a valid quantity or priority.
    assert validate_order(Order("o", "ABC123", True, "NA")) != []
    assert validate_order(Order("o", "ABC123", 1, "NA", True)) != []
    # SQLite would coerce '5' to 5; the model type does not allow it.
    assert validate_order(Order("o", "ABC123", "5", "NA")) != []
    assert validate_order(Order("o", None, 1, "NA")) != []


def test_validate_matches_schema_for_in_type_values():
    """Insert the same values into SQLite using db/schema.sql; the app must
    accept exactly the rows the database accepts."""
    schema = SCHEMA_PATH.read_text()
    skus = [
        "A" * 0, "A" * 5, "A" * 6, "A" * 16, "A" * 17,
        "ABCDEéF",            # 6 characters, 7 bytes
        "\U0001F600" * 6,          # 6 characters, 24 bytes
        "ABC\x00DEF",              # embedded NUL
        "ABCDEF\x00",
    ]
    quantities = [-1, 0, 1, 2, 98, 99, 100, 249, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "latam", "US", "", " NA"]
    priorities = [-1, 0, 1, 2, 3]
    ids = ["o1", ""]

    mismatches = []
    for oid, sku, qty, region, prio in itertools.product(ids, skus, quantities, regions, priorities):
        order = Order(oid, sku, qty, region, prio)
        db = sqlite3.connect(":memory:")
        try:
            db.executescript(schema)
            try:
                db.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                    (oid, sku, qty, region, prio),
                )
                db_accepts = True
            except sqlite3.IntegrityError:
                db_accepts = False
        finally:
            db.close()
        app_accepts = validate_order(order) == []
        if app_accepts != db_accepts:
            mismatches.append((oid, sku, qty, region, prio, db_accepts, app_accepts))

    assert not mismatches, f"app/schema disagree on {len(mismatches)} rows, first: {mismatches[:3]}"
