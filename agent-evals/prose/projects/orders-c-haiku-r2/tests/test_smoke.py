import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = (Path(__file__).resolve().parent.parent / "db" / "schema.sql").read_text()


def _valid(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
    """Insert the order into a fresh in-memory copy of db/schema.sql."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA)
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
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


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,DEF456,1,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF456", 1, "NA", 0),
    ]


def test_orders_from_csv_accepts_reordered_columns():
    text = "region,priority,quantity,sku,id\nAPAC,1,7,ABC123,o9\n"
    assert orders_from_csv(text) == [Order("o9", "ABC123", 7, "APAC", 1)]


def test_orders_from_csv_header_only_and_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    assert orders_from_csv("") == []


def test_orders_from_csv_rejects_missing_columns():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,1,NA\n")
    except ValueError as exc:
        assert "priority" in str(exc)
    else:
        raise AssertionError("expected ValueError for missing column")


def test_orders_from_csv_rejects_bad_numbers_with_line():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,lots,NA,0\n")
    except ValueError as exc:
        assert str(exc).startswith("line 2:")
    else:
        raise AssertionError("expected ValueError for non-integer quantity")


def test_orders_from_csv_rejects_short_rows():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,1\n")
    except ValueError as exc:
        assert "line 2" in str(exc)
    else:
        raise AssertionError("expected ValueError for short row")


def test_validate_accepts_valid_order():
    assert validate_order(_valid()) == []


def test_validate_accepts_schema_boundaries():
    assert validate_order(_valid(sku="ABCDEF")) == []
    assert validate_order(_valid(sku="ABCDEFGHIJKLMNOP")) == []  # 16 chars
    assert validate_order(_valid(quantity=1)) == []
    assert validate_order(_valid(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_valid(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_valid(priority=priority)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_valid(quantity=max_quantity())) == []
    assert validate_order(_valid(quantity=max_quantity() + 1))
    assert _db_accepts(_valid(quantity=max_quantity()))
    assert not _db_accepts(_valid(quantity=max_quantity() + 1))


def test_split_bulk_returns_small_orders_unchanged():
    order = _valid(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    order = _valid(quantity=1)
    assert split_bulk(order) == [order]


def test_split_bulk_splits_over_limit():
    order = _valid(id="big", sku="ABCDEFGH", region="LATAM", priority=2, quantity=251)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["big-1", "big-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert sum(p.quantity for p in parts) == 251
    for p in parts:
        assert (p.sku, p.region, p.priority) == ("ABCDEFGH", "LATAM", 2)
        assert validate_order(p) == []
        assert _db_accepts(p)


def test_split_bulk_exact_multiple_and_larger_remainder():
    assert [p.quantity for p in split_bulk(_valid(quantity=500))] == [250, 250]
    parts = split_bulk(_valid(quantity=501))
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [250, 250, 1]


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(_valid(quantity=500))) == 2


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = _valid(quantity=None)
    assert split_bulk(order) == [order]


def test_validate_rejects_sku_length():
    assert validate_order(_valid(sku="ABCDE"))  # 5 chars
    assert validate_order(_valid(sku="ABCDEFGHIJKLMNOPQ"))  # 17 chars


def test_validate_counts_sku_characters_not_bytes():
    # Six characters, more than six bytes in UTF-8: the schema counts characters.
    assert validate_order(_valid(sku="ÄÖÜßéè")) == []


def test_validate_sku_length_stops_at_nul_like_sqlite():
    # SQLite's length() stops at the first NUL, so this is 6 characters to the database.
    assert validate_order(_valid(sku="ABCDEF\x00ZZZZZZZZZZZZZZZZ")) == []
    assert validate_order(_valid(sku="ABC\x00DEFGHIJKLMNOP"))  # 3 characters to the database


def test_validate_rejects_quantity_out_of_range():
    assert validate_order(_valid(quantity=0))
    assert validate_order(_valid(quantity=251))
    assert validate_order(_valid(quantity=-1))


def test_validate_rejects_bad_region():
    assert validate_order(_valid(region="na"))
    assert validate_order(_valid(region="MARS"))
    assert validate_order(_valid(region=""))


def test_validate_rejects_bad_priority():
    assert validate_order(_valid(priority=3))
    assert validate_order(_valid(priority=-1))


def test_validate_rejects_nulls_and_wrong_types():
    assert validate_order(_valid(sku=None))
    assert validate_order(_valid(quantity=None))
    assert validate_order(_valid(region=None))
    assert validate_order(_valid(priority=None))
    assert validate_order(_valid(quantity=True))
    assert validate_order(_valid(priority=False))
    assert validate_order(_valid(quantity=5.0))
    assert validate_order(_valid(sku=123456))


def test_validate_returns_readable_messages():
    errors = validate_order(_valid(sku="AB", quantity=0, region="MARS", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database_on_declared_types():
    # Oracle: for every value of the declared types, the validator must agree
    # with whether SQLite, loaded with db/schema.sql, accepts the insert.
    skus = ["ABCDE", "ABCDEF", "ABCDEFGHIJKL", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "", "AB\x00CDEFGH", "ABCDEF\x00XYZXYZXYZXYZ"]
    quantities = [0, 1, 50, 99, 100, 250, 251, -5]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "MARS", ""]
    priorities = [-1, 0, 1, 2, 3]
    cases = [_valid(sku=s) for s in skus]
    cases += [_valid(quantity=q) for q in quantities]
    cases += [_valid(region=r) for r in regions]
    cases += [_valid(priority=p) for p in priorities]
    for order in cases:
        app_ok = validate_order(order) == []
        db_ok = _db_accepts(order)
        assert app_ok == db_ok, (order, app_ok, db_ok)
