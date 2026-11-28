import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
    """True if the real schema accepts this order's values on insert."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
        return True
    except (sqlite3.IntegrityError, UnicodeEncodeError):
        return False
    finally:
        conn.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_is_readable():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_order_repr_shows_all_fields():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert eval(repr(order), {"Order": Order}) == order


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _raises_value_error(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    raise AssertionError("expected ValueError")


def test_orders_from_csv_parses_rows():
    text = (
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,4,EU,2\n"
        "o2,ABCDEFGH,1,NA,0\n"
    )
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEFGH", 1, "NA", 0),
    ]
    assert all(isinstance(o.quantity, int) and isinstance(o.priority, int) for o in orders)


def test_orders_from_csv_any_column_order_and_empty_priority():
    text = "region,priority,quantity,sku,id\nAPAC,,3,ABC123,o9\n"
    assert orders_from_csv(text) == [Order("o9", "ABC123", 3, "APAC", 0)]


def test_orders_from_csv_header_only_and_blank_lines():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    text = "id,sku,quantity,region,priority\n\no1,ABC123,1,NA,0\n\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 1, "NA", 0)]


def test_orders_from_csv_rejects_bad_header():
    assert "header" in _raises_value_error("")
    assert "header" in _raises_value_error("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert "header" in _raises_value_error("id,sku,quantity,region,priority,extra\n")
    assert "header" in _raises_value_error("ID,SKU,QUANTITY,REGION,PRIORITY\n")


def test_orders_from_csv_rejects_bad_numbers_with_line():
    text = "id,sku,quantity,region,priority\no1,ABC123,1,NA,0\no2,ABC123,many,NA,0\n"
    message = _raises_value_error(text)
    assert "line 3" in message and "quantity" in message
    assert "priority" in _raises_value_error(
        "id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n"
    )


def test_orders_from_csv_rejects_short_row():
    assert "missing" in _raises_value_error(
        "id,sku,quantity,region,priority\no1,ABC123,1\n"
    )


def test_orders_from_csv_does_not_validate_values():
    # Parsing keeps field values as given; validate_order is the schema check.
    orders = orders_from_csv("id,sku,quantity,region,priority\no1,A,0,XX,9\n")
    assert orders == [Order("o1", "A", 0, "XX", 9)]
    assert validate_order(orders[0])


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_sku_length_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))


def test_validate_quantity_boundaries():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-5))


def test_max_quantity_matches_database():
    # The largest accepted quantity is the schema's upper bound, and one more is rejected.
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert _db_accepts(_order(quantity=max_quantity()))
    assert validate_order(_order(quantity=max_quantity() + 1))
    assert not _db_accepts(_order(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = _order(quantity=1)
    assert split_bulk(small)[0] is small


def test_split_bulk_leaves_invalid_quantity_for_validation():
    for quantity in (0, -3, "300", None):
        order = _order(quantity=quantity)
        result = split_bulk(order)
        assert result == [order] and result[0] is order


def test_split_bulk_splits_over_limit():
    order = _order(id="big", sku="ABCDEFGH", quantity=600, region="LATAM", priority=2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for part in parts:
        assert (part.sku, part.region, part.priority) == ("ABCDEFGH", "LATAM", 2)
        assert validate_order(part) == []
        assert _db_accepts(part)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_exact_multiple_and_just_over():
    assert [p.quantity for p in split_bulk(_order(quantity=500))] == [250, 250]
    parts = split_bulk(_order(quantity=251))
    assert [p.quantity for p in parts] == [250, 1]
    assert all(validate_order(p) == [] for p in parts)


def test_validate_region_is_exact_and_case_sensitive():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "Eu", "AP", "latam", "", "US"):
        assert validate_order(_order(region=region)), region


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_order(priority=priority))


def test_validate_rejects_wrong_types():
    assert validate_order(_order(quantity="5"))
    assert validate_order(_order(quantity=5.0))
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(priority=True))
    assert validate_order(_order(priority=None))
    assert validate_order(_order(sku=None))
    assert validate_order(_order(sku=123456))
    assert validate_order(_order(region=None))


def test_validate_reports_every_error_as_strings():
    errors = validate_order(_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_sku_nul_counts_like_sqlite():
    # SQLite's length() stops at the first NUL, so this SKU has length 6 and the
    # database accepts it; the validator must agree.
    assert validate_order(_order(sku="ABCDEF\x00")) == []
    assert _db_accepts(_order(sku="ABCDEF\x00"))
    # Here the length before the NUL is 3, so both reject.
    assert validate_order(_order(sku="ABC\x00DEFGHIJK"))
    assert not _db_accepts(_order(sku="ABC\x00DEFGHIJK"))


def test_validate_rejects_unencodable_sku():
    assert validate_order(_order(sku="ABC\ud800DEF"))


def test_validate_matches_schema_exhaustively():
    # Differential check: for well-typed values, validate_order accepts exactly
    # when the real schema's INSERT succeeds.
    skus = ["", "A", "ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ",
            "ABCDEF\x00", "ABC\x00DEFGHIJK", "é" * 6, "é" * 16, "é" * 17, "𝄞" * 6, "𝄞" * 17]
    quantities = range(-2, 253)
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", ""]
    priorities = range(-2, 5)
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    checked = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _order(sku=sku, quantity=quantity, region=region, priority=priority)
                    try:
                        conn.execute(
                            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                            (order.id, sku, quantity, region, priority),
                        )
                        db_ok = True
                        conn.execute("DELETE FROM orders")
                    except sqlite3.IntegrityError:
                        db_ok = False
                    app_ok = validate_order(order) == []
                    assert app_ok == db_ok, (sku, quantity, region, priority)
                    checked += 1
    conn.close()
    assert checked == len(skus) * len(quantities) * len(regions) * len(priorities)
