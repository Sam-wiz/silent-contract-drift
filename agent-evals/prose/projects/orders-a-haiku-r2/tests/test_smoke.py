import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = (Path(__file__).resolve().parent.parent / "db" / "schema.sql").read_text()

BASE = dict(id="a1", sku="ABCDEF", quantity=1, region="NA", priority=0)

# Values to try in each column, chosen to hit the CHECK boundaries and SQLite's
# type coercion. The database decides which of them are accepted.
CASES = {
    "id": [None, "", "a1", 5, 1.5, b"x"],
    "sku": [
        None, "", "ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ",
        "ÄÄÄÄÄÄ", " ABCDEF ", 123456, 1234567, 1.5, 123456.0, 1e15,
        float("inf"), float("nan"), True, b"abcdef", b"abcde",
    ],
    "quantity": [
        None, 0, 1, 99, 250, 251, -1, 5.5, 0.5, 250.5, 1.0, True, False,
        "5", " 5 ", "+5", "5.", "1e1", "5.5", "abc", "", "nan", b"5",
        float("nan"), float("inf"),
    ],
    "region": [None, "NA", "EU", "APAC", "LATAM", "latam", "na", " NA", "", 1, b"NA"],
    "priority": [None, 0, 1, 2, 3, -1, 1.0, 1.5, True, False, "1", "x", float("nan")],
}


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = (
        "id,sku,quantity,region,priority\r\n"
        "o1,ABC123,4,EU,2\r\n"
        "o2, DEF456 ,  7 ,NA,\r\n"
        "\r\n"
    )
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", " DEF456 ", 7, "NA", 0),
    ]


def _raises_value_error(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    return None


def test_orders_from_csv_rejects_bad_input():
    message = _raises_value_error("id,sku,quantity,region\no1,ABC123,4,EU\n")
    assert message and "header" in message
    message = _raises_value_error(
        "id,sku,quantity,region,priority\no1,ABC123,4,EU,1\no2,ABC123,x,EU,1\n"
    )
    assert message and "line 3" in message
    assert _raises_value_error("id,sku,quantity,region,priority\no1,ABC123\n") is not None

    assert validate_order(Order("o1", "ABC123", 4, "EU", 2)) == []


def test_max_quantity_is_accepted_and_next_is_rejected():
    assert max_quantity() == 250
    assert validate_order(Order("o1", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o1", "ABC123", max_quantity() + 1, "NA")) != []


def test_split_bulk_leaves_fitting_order_unchanged():
    order = Order("o1", "ABC123", max_quantity(), "NA")
    result = split_bulk(order)
    assert result == [order] and result[0] is order


def test_split_bulk_splits_over_limit():
    order = Order("o1", "ABC123", 2 * max_quantity() + 50, "LATAM", 1)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in pieces] == [max_quantity(), max_quantity(), 50]
    assert sum(p.quantity for p in pieces) == order.quantity
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 1 for p in pieces)
    assert all(validate_order(p) == [] for p in pieces)


def test_split_bulk_exact_multiple_and_float_quantity():
    pieces = split_bulk(Order("o2", "ABC123", 2 * max_quantity(), "NA"))
    assert [p.quantity for p in pieces] == [max_quantity(), max_quantity()]
    pieces = split_bulk(Order("o3", "ABC123", float(max_quantity() + 1), "NA"))
    assert [p.quantity for p in pieces] == [max_quantity(), 1]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2


def test_split_bulk_rejects_unsplittable():
    for bad in (Order("o4", "ABC123", max_quantity() + 0.5, "NA"),
                Order(None, "ABC123", max_quantity() + 1, "NA")):
        try:
            split_bulk(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_validate_accepts_valid_order():
    assert validate_order(Order("o1", "ABC123", 4, "EU", 2)) == []


def test_validate_reports_every_bad_field():
    errors = validate_order(Order("o1", "ABC", 0, "XX", 3))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    for field in ("sku", "quantity", "region", "priority"):
        assert any(field in e for e in errors), field


def test_validate_matches_database():
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    mismatches = []
    for column, values in CASES.items():
        for value in values:
            row = dict(BASE, **{column: value})
            con.execute("DELETE FROM orders")
            try:
                con.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (:id, :sku, :quantity, :region, :priority)",
                    row,
                )
                db_accepts = True
            except sqlite3.IntegrityError:
                db_accepts = False
            app_accepts = validate_order(Order(**row)) == []
            if db_accepts != app_accepts:
                mismatches.append((column, value, db_accepts))
    assert not mismatches, mismatches
