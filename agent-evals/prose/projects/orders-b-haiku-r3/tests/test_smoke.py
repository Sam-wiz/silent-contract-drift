import itertools
import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,XYZ789,1,NA,0\n\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "XYZ789", 1, "NA", 0),
    ]


def test_orders_from_csv_keeps_values_unchecked():
    # Parsing does not range-check; validate_order does that.
    (order,) = orders_from_csv("id,sku,quantity,region,priority\no1,AB,0,XX,9\n")
    assert order.quantity == 0 and order.region == "XX" and order.priority == 9


def test_orders_from_csv_rejects_bad_input():
    def rejects(text):
        try:
            orders_from_csv(text)
        except ValueError:
            return True
        return False

    assert rejects("")
    assert rejects("sku,id,quantity,region,priority\nABC123,o1,1,NA,0\n")
    assert rejects("id,sku,quantity,region,priority\no1,ABC123,1,NA\n")
    assert rejects("id,sku,quantity,region,priority\no1,ABC123,1,NA,0,extra\n")
    assert rejects("id,sku,quantity,region,priority\no1,ABC123,many,NA,0\n")
    assert rejects("id,sku,quantity,region,priority\no1,ABC123,1,NA,\n")


def test_validate_accepts_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA", 2)) == []


def test_validate_sku_bounds():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 chars
    assert validate_order(Order("o", "ABCDEF", 1, "NA")) == []  # 6
    assert validate_order(Order("o", "A" * 16, 1, "NA")) == []  # 16
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # 17
    assert validate_order(Order("o", "ÄBCDEF", 1, "NA")) == []  # 6 characters, multibyte


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_split_bulk_fitting_order_unchanged():
    order = Order("o", "ABC123", max_quantity(), "NA", 1)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order


def test_split_bulk_splits_and_each_piece_validates():
    order = Order("o", "ABC123", 600, "LATAM", 2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert sum(p.quantity for p in pieces) == 600
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in pieces)
    assert all(validate_order(p) == [] for p in pieces)
    assert order.quantity == 600  # input not mutated


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_exact_multiple_and_just_over():
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 500, "NA"))] == [250, 250]
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 251, "NA"))] == [250, 1]


def test_split_bulk_rejects_non_integer_quantity():
    for quantity in (None, True, 5.0, "10"):
        try:
            split_bulk(Order("o", "ABC123", quantity, "NA"))
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {quantity!r}")


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 99, "NA")) == []
    assert validate_order(Order("o", "ABC123", 250, "NA")) == []
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", True, "NA"))  # bool is not an integer here
    assert validate_order(Order("o", "ABC123", 5.0, "NA"))


def test_validate_region():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    for region in ("na", "XX", "", " NA", "APACX", None):
        assert validate_order(Order("o", "ABC123", 1, region)), region


def test_validate_priority():
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []
    for priority in (-1, 3, True, None):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)), priority


def test_validate_reports_every_problem():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_missing_fields():
    class Empty:
        pass

    assert len(validate_order(Empty())) == 4


def _schema_accepts(row):
    """Insert one row into the real schema in SQLite; True if the DB accepts it."""
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(SCHEMA.read_text())
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o", *row),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()


def test_validate_matches_schema():
    # Compare the app's verdict with the database's on a grid of values,
    # including the boundaries and NULLs. Values of the wrong Python type
    # (bool, float, non-str) are covered by the explicit tests above.
    skus = ["", "ABCDE", "ABCDEF", "A" * 16, "A" * 17, "ÄBCDEF", "ÄBCDE", None]
    quantities = [None, 0, 1, 2, 98, 99, 100, 250, 251, -1]
    regions = [None, "NA", "EU", "APAC", "LATAM", "na", "XX", "", " NA", "APACX"]
    priorities = [None, -1, 0, 1, 2, 3]
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        order = Order("o", sku, quantity, region, priority)
        app_ok = validate_order(order) == []
        db_ok = _schema_accepts((sku, quantity, region, priority))
        assert app_ok == db_ok, (sku, quantity, region, priority, validate_order(order), db_ok)
