import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def valid_order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_order_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert order == Order(id="o1", sku="ABC123", quantity=4, region="EU", priority=2)


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,DEF456,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF456", 1, "NA", 0),
    ]


def test_orders_from_csv_empty_priority_defaults_to_zero():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 4, "EU", 0)]


def test_orders_from_csv_header_only_and_blank_lines():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    text = "id,sku,quantity,region,priority\n\no1,ABC123,4,EU,1\n\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 4, "EU", 1)]


def test_orders_from_csv_rejects_bad_header():
    for text in ["", "id,sku,quantity,region\n", "sku,id,quantity,region,priority\n"]:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for header in {text!r}")


def test_orders_from_csv_rejects_bad_rows():
    header = "id,sku,quantity,region,priority\n"
    bad_rows = [
        "o1,ABC123,4,EU\n",            # too few fields
        "o1,ABC123,4,EU,1,extra\n",    # too many fields
        "o1,ABC123,four,EU,1\n",       # non-integer quantity
        "o1,ABC123,4,EU,high\n",       # non-integer priority
    ]
    for row in bad_rows:
        try:
            orders_from_csv(header + row)
        except ValueError as exc:
            assert str(exc).startswith("line 2:"), exc
            continue
        raise AssertionError(f"expected ValueError for row {row!r}")


def test_validate_accepts_valid_order():
    assert validate_order(valid_order()) == []


def test_validate_sku_length_boundaries():
    assert validate_order(valid_order(sku="A" * 5)) != []
    assert validate_order(valid_order(sku="A" * 6)) == []
    assert validate_order(valid_order(sku="A" * 16)) == []
    assert validate_order(valid_order(sku="A" * 17)) != []


def test_validate_sku_length_counts_characters_not_bytes():
    assert validate_order(valid_order(sku="Ä" * 6)) == []


def test_validate_sku_length_stops_at_nul_like_sqlite():
    # SQLite's length() stops at the first NUL, so this is 6 long to the DB.
    assert validate_order(valid_order(sku="ABCDEF\x00XXXXXX")) == []
    assert validate_order(valid_order(sku="ABCDE\x00XXXXXXXXX")) != []


def test_validate_quantity_boundaries():
    assert validate_order(valid_order(quantity=0)) != []
    assert validate_order(valid_order(quantity=1)) == []
    assert validate_order(valid_order(quantity=250)) == []
    assert validate_order(valid_order(quantity=251)) != []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(valid_order(quantity=max_quantity())) == []
    assert validate_order(valid_order(quantity=max_quantity() + 1)) != []
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())
    con.execute("INSERT INTO orders VALUES ('a', 'ABCDEF', ?, 'NA', 0)", (max_quantity(),))
    try:
        con.execute("INSERT INTO orders VALUES ('b', 'ABCDEF', ?, 'NA', 0)", (max_quantity() + 1,))
    except sqlite3.IntegrityError:
        return
    raise AssertionError("database accepted quantity above max_quantity()")


def test_split_bulk_returns_fitting_order_unchanged():
    order = valid_order(quantity=max_quantity())
    parts = split_bulk(order)
    assert len(parts) == 1 and parts[0] is order
    order = valid_order(quantity=1)
    assert split_bulk(order) == [order]


def test_split_bulk_splits_over_limit_into_valid_orders():
    order = valid_order(id="big", sku="ABCDEF", quantity=600, region="EU", priority=2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for p in parts:
        assert validate_order(p) == []
        assert (p.sku, p.region, p.priority) == ("ABCDEF", "EU", 2)


def test_split_bulk_exact_multiple_and_database_accepts_parts():
    order = valid_order(id="x", quantity=500)
    parts = split_bulk(order)
    assert [p.quantity for p in parts] == [250, 250]
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())
    for p in parts:
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (p.id, p.sku, p.quantity, p.region, p.priority),
        )
    assert con.execute("SELECT SUM(quantity) FROM orders").fetchone()[0] == 500


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(valid_order(id="x", quantity=500))) == 2


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = valid_order(quantity=None)
    assert split_bulk(order) == [order]


def test_validate_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(valid_order(region=region)) == []
    for region in ("na", " NA", "US", "", "APAC "):
        assert validate_order(valid_order(region=region)) != []


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(valid_order(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(valid_order(priority=priority)) != []


def test_validate_rejects_null_and_wrong_types():
    assert validate_order(valid_order(sku=None)) != []
    assert validate_order(valid_order(quantity=None)) != []
    assert validate_order(valid_order(region=None)) != []
    assert validate_order(valid_order(priority=None)) != []
    assert validate_order(valid_order(quantity="5")) != []
    assert validate_order(valid_order(quantity=True)) != []


def test_validate_reports_every_error():
    errors = validate_order(valid_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_sqlite_schema():
    # Run the real schema in SQLite and check that validate_order agrees with
    # the database on accept/reject across a grid of values per column.
    sku_values = ["", "A" * 5, "A" * 6, "A" * 16, "A" * 17, "Ä" * 6, "ABCDE\x00XXXXXXXXX"]
    quantity_values = [0, 1, 2, 249, 250, 251, -1]
    region_values = ["NA", "EU", "APAC", "LATAM", "na", "", "US"]
    priority_values = [0, 1, 2, 3, -1]
    ids = ["o1", ""]

    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())

    for oid, sku, qty, region, prio in itertools.product(
        ids, sku_values, quantity_values, region_values, priority_values
    ):
        order = Order(oid, sku, qty, region, prio)
        con.execute("DELETE FROM orders")
        try:
            con.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (oid, sku, qty, region, prio),
            )
            db_accepts = True
        except sqlite3.IntegrityError:
            db_accepts = False
        app_accepts = validate_order(order) == []
        assert app_accepts == db_accepts, (order, validate_order(order))
