import itertools
import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(sku="ABC123", quantity=1, region="NA", priority=0):
    return Order("o1", sku, quantity, region, priority)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_repr_is_unambiguous():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert repr(Order("o2", "ABC123", 1, "NA")).endswith("priority=0)")


def test_order_str_is_human_readable():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,XYZ999,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "XYZ999", 1, "NA", 0),
    ]


def test_orders_from_csv_accepts_reordered_columns_and_quoted_values():
    text = 'priority,region,quantity,sku,id\n1,"NA",3,"ABC,123",o9\n'
    assert orders_from_csv(text) == [Order("o9", "ABC,123", 3, "NA", 1)]


def test_orders_from_csv_header_only_and_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    try:
        orders_from_csv("")  # no header at all is malformed, not an empty file
    except ValueError as e:
        assert "header" in str(e)
    else:
        raise AssertionError("expected ValueError for empty input")


def test_orders_from_csv_rejects_bad_header():
    for text in (
        "id,sku,quantity,region\no1,ABC123,1,NA\n",  # missing priority
        "id,sku,quantity,region,priority,extra\n",  # extra column
        "ID,sku,quantity,region,priority\n",  # case differs
    ):
        try:
            orders_from_csv(text)
        except ValueError as e:
            assert "header" in str(e)
        else:
            raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_rejects_non_integer_numbers_with_line():
    text = "id,sku,quantity,region,priority\no1,ABC123,1,NA,0\no2,ABC123,x,NA,0\n"
    try:
        orders_from_csv(text)
    except ValueError as e:
        assert "line 3" in str(e) and "quantity" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    order = _order(quantity=1)
    assert split_bulk(order)[0] is order


def test_split_bulk_splits_over_limit_into_accepted_orders():
    order = Order("o1", "ABC123", 251, "LATAM", 2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o1-1", "o1-2"]
    assert [p.quantity for p in pieces] == [250, 1]
    assert all(validate_order(p) == [] for p in pieces)
    assert all((p.sku, p.region, p.priority) == ("ABC123", "LATAM", 2) for p in pieces)
    assert sum(p.quantity for p in pieces) == 251
    # The original is not modified.
    assert order.id == "o1" and order.quantity == 251


def test_split_bulk_multiple_full_pieces_and_remainder():
    pieces = split_bulk(_order(quantity=600))
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert [p.id for p in pieces] == ["o1-1", "o1-2", "o1-3"]
    assert sum(p.quantity for p in pieces) == 600


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_rejects_unfixable_order():
    try:
        split_bulk(_order(quantity=300, sku="ABC"))  # sku too short
    except ValueError as e:
        assert "sku" in str(e)
    else:
        raise AssertionError("expected ValueError")
    try:
        split_bulk(_order(quantity=300.5))
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError for fractional quantity")


def test_validate_accepts_schema_boundaries():
    assert validate_order(_order(sku="ABCDEF")) == []  # 6 chars
    assert validate_order(_order(sku="A" * 16)) == []  # 16 chars
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_validate_rejects_sku_length_outside_bounds():
    assert validate_order(_order(sku="ABCDE"))  # 5
    assert validate_order(_order(sku="A" * 17))  # 17
    assert validate_order(_order(sku=""))


def test_validate_rejects_sku_none():
    assert validate_order(_order(sku=None))


def test_validate_does_not_strip_sku_whitespace():
    # The DB counts the spaces, so "  ABC  " (7 chars) is valid.
    assert validate_order(_order(sku="  ABC  ")) == []


def test_validate_rejects_quantity_outside_range():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))


def test_validate_rejects_quantity_none_and_non_numeric_text():
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(quantity="x"))
    assert validate_order(_order(quantity=float("nan")))


def test_validate_rejects_bad_region():
    assert validate_order(_order(region="eu"))  # case-sensitive, as in the CHECK
    assert validate_order(_order(region="US"))
    assert validate_order(_order(region=None))
    assert validate_order(_order(region=1))


def test_validate_rejects_bad_priority():
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))
    assert validate_order(_order(priority=0.5))
    assert validate_order(_order(priority=None))


def test_validate_mirrors_sqlite_coercions():
    # Behaviour observed from SQLite with db/schema.sql; see validate.py.
    assert validate_order(_order(sku=123456)) == []  # stored as "123456"
    assert validate_order(_order(quantity=5.5)) == []  # REAL 5.5 passes the CHECK
    assert validate_order(_order(quantity="5")) == []  # converted to INTEGER 5
    assert validate_order(_order(quantity=True)) == []  # stored as 1
    assert validate_order(_order(priority=1.0)) == []  # equals 1


def test_validate_matches_database_schema():
    """Differential check: validate_order accepts exactly what schema.sql accepts."""
    schema_sql = SCHEMA.read_text()
    skus = [
        "ABCDEF", "ABCDE", "A" * 16, "A" * 17, "", "  ABC  ", "é" * 6,
        123456, 12345, 1234567890123, -12345, None, True, 1.5, 123456.0,
        float("nan"), b"ABCDEF", b"ABCDE",
    ]
    quantities = [
        0, 1, 99, 250, 251, -1, 5.0, 5.5, 250.5, 251.0, "5", " 5 ", "5.5", "x", "",
        True, False, None, float("nan"), "1e1", b"5",
    ]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", "", None, 1]
    priorities = [0, 1, 2, 3, -1, 0.5, 1.0, "2", "x", True, None, float("nan")]

    # One connection for all rows: a fresh in-memory DB per case is far slower.
    con = sqlite3.connect(":memory:")
    con.executescript(schema_sql)
    mismatches = []
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        con.execute("DELETE FROM orders")
        try:
            con.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                ("x", sku, quantity, region, priority),
            )
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        app_ok = not validate_order(_order(sku=sku, quantity=quantity, region=region, priority=priority))
        if db_ok != app_ok:
            mismatches.append((sku, quantity, region, priority, db_ok, app_ok))
    con.close()
    assert not mismatches, f"{len(mismatches)} mismatches, first: {mismatches[:5]}"
