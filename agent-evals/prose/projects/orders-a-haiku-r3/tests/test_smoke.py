import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert eval(repr(order)) == order


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2, abc123 ,1,NA,\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", " abc123 ", 1, "NA", 0),
    ]


def test_orders_from_csv_header_any_order_and_empty_input():
    assert orders_from_csv("") == []
    assert orders_from_csv("priority,region,quantity,sku,id\n1,EU,3,ABC123,o9\n") == [
        Order("o9", "ABC123", 3, "EU", 1)
    ]


def test_orders_from_csv_rejects_bad_header():
    for text in ("id,sku,quantity,region\n", "id,sku,quantity,region,priority,extra\n"):
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert "header" in str(exc)
        else:
            raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_rejects_bad_number_with_line():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,0\no2,ABC123,many,EU,0\n"
    try:
        orders_from_csv(text)
    except ValueError as exc:
        assert str(exc).startswith("line 3")
    else:
        raise AssertionError("expected ValueError")


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _valid(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_order():
    assert validate_order(_valid()) == []


def test_validate_sku_length_boundaries():
    assert validate_order(_valid(sku="A" * 6)) == []
    assert validate_order(_valid(sku="A" * 16)) == []
    assert validate_order(_valid(sku="A" * 5)) != []
    assert validate_order(_valid(sku="A" * 17)) != []
    assert validate_order(_valid(sku="")) != []


def test_validate_sku_is_not_normalized():
    # The schema measures the raw value, so padding counts toward the length.
    assert validate_order(_valid(sku=" ABC12 ")) == []
    assert validate_order(_valid(sku=" ABC1")) != []


def test_validate_quantity_boundaries():
    assert validate_order(_valid(quantity=1)) == []
    assert validate_order(_valid(quantity=250)) == []
    assert validate_order(_valid(quantity=0)) != []
    assert validate_order(_valid(quantity=251)) != []
    assert validate_order(_valid(quantity=-1)) != []


def test_split_bulk_leaves_fitting_order_unchanged():
    from orders.validate import split_bulk

    order = _valid(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order


def test_split_bulk_splits_over_limit():
    from orders.validate import split_bulk

    order = _valid(id="big", quantity=600, priority=2, region="LATAM")
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert sum(p.quantity for p in pieces) == 600
    for p in pieces:
        assert p.sku == order.sku and p.region == "LATAM" and p.priority == 2
        assert validate_order(p) == []

    just_over = split_bulk(_valid(quantity=251))
    assert [p.quantity for p in just_over] == [250, 1]


def test_split_bulk_quantity_500_returns_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(_valid(quantity=500))) == 2


def test_split_bulk_pieces_are_accepted_by_database():
    from orders.validate import split_bulk

    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    for p in split_bulk(_valid(id="x", quantity=777)):
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (p.id, p.sku, p.quantity, p.region, p.priority),
        )
    total = conn.execute("SELECT SUM(quantity), COUNT(*) FROM orders").fetchone()
    conn.close()
    assert total == (777, 4)


def test_max_quantity_matches_database():
    from orders.validate import max_quantity

    assert max_quantity() == 250
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    conn.execute(
        "INSERT INTO orders (id, sku, quantity, region) VALUES (?, ?, ?, ?)",
        ("ok", "ABC123", max_quantity(), "NA"),
    )
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region) VALUES (?, ?, ?, ?)",
            ("over", "ABC123", max_quantity() + 1, "NA"),
        )
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError("database accepted quantity above max_quantity()")
    finally:
        conn.close()
    assert validate_order(_valid(quantity=max_quantity())) == []
    assert validate_order(_valid(quantity=max_quantity() + 1)) != []


def test_regions_match_schema():
    import re

    from orders.validate import REGIONS

    match = re.search(r"region\s+.*?CHECK \(region IN \(([^)]*)\)\)", SCHEMA.read_text())
    assert match, "region CHECK not found in db/schema.sql"
    schema_regions = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == schema_regions


def test_validate_region_is_exact():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_valid(region=region)) == []
    for region in ("na", "US", "APAC ", "latam", ""):
        assert validate_order(_valid(region=region)) != []


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_valid(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_valid(priority=priority)) != []


def test_validate_rejects_nulls_and_wrong_types():
    assert validate_order(_valid(sku=None)) != []
    assert validate_order(_valid(quantity=None)) != []
    assert validate_order(_valid(region=None)) != []
    assert validate_order(_valid(priority=None)) != []
    assert validate_order(_valid(sku=123456)) != []
    assert validate_order(_valid(quantity=5.0)) != []
    assert validate_order(_valid(quantity=True)) != []
    assert validate_order(_valid(priority=False)) != []


def test_validate_returns_readable_messages():
    errors = validate_order(_valid(sku="AB", quantity=251, region="XX", priority=7))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database_schema():
    # Differential check: the app validator must agree with SQLite's enforcement
    # of db/schema.sql on every combination of these representative values.
    skus = ["", "ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", " ABC12 ", "é" * 6, None]
    quantities = [0, 1, 50, 250, 251, -1, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", "", None]
    priorities = [0, 1, 2, 3, -1, None]

    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    n = 0
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        n += 1
        order = Order(f"id{n}", sku, quantity, region, priority)
        try:
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (order.id, sku, quantity, region, priority),
            )
            db_accepts = True
        except sqlite3.IntegrityError:
            db_accepts = False
        app_accepts = validate_order(order) == []
        assert app_accepts == db_accepts, (sku, quantity, region, priority, db_accepts)
    conn.close()
