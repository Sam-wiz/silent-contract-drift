import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,DEF456,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF456", 1, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_blank_lines():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    text = "id,sku,quantity,region,priority\n\no1,ABC123,4,EU,1\n\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 4, "EU", 1)]


def test_orders_from_csv_blank_priority_defaults_to_zero():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,\n"
    assert orders_from_csv(text)[0].priority == 0


def test_orders_from_csv_keeps_values_unvalidated():
    # Parsing does not validate; validate_order is the gate.
    text = "id,sku,quantity,region,priority\no1,ab,0,XX,9\n"
    order = orders_from_csv(text)[0]
    assert (order.sku, order.quantity, order.region, order.priority) == ("ab", 0, "XX", 9)


def test_orders_from_csv_rejects_bad_input():
    header = "id,sku,quantity,region,priority\n"
    bad = [
        "",  # no header
        "id,sku,quantity,region\n",  # wrong header
        "sku,id,quantity,region,priority\n",  # reordered header
        header + "o1,ABC123,four,EU,0\n",  # non-integer quantity
        header + "o1,ABC123,4,EU,high\n",  # non-integer priority
        header + "o1,ABC123,4,EU\n",  # too few fields
        header + "o1,ABC123,4,EU,0,extra\n",  # too many fields
    ]
    for text in bad:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_error_names_line():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,4,EU,0\no2,ABC123,x,EU,0\n")
    except ValueError as exc:
        assert "line 3" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o", "ABC123", 250, "NA")
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = Order("o", "ABC123", 1, "NA")
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_over_limit():
    order = Order("o", "ABC123", 251, "EU", 2)
    pieces = split_bulk(order)
    assert pieces == [
        Order("o-1", "ABC123", 250, "EU", 2),
        Order("o-2", "ABC123", 1, "EU", 2),
    ]


def test_split_bulk_pieces_sum_and_are_accepted():
    order = Order("o", "ABC123", 600, "APAC", 1)
    pieces = split_bulk(order)
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert [p.id for p in pieces] == ["o-1", "o-2", "o-3"]
    assert sum(p.quantity for p in pieces) == 600
    for piece in pieces:
        assert validate_order(piece) == [], piece
        assert _db_accepts((piece.sku, piece.quantity, piece.region, piece.priority))


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = Order("o", "ABC123", None, "NA")
    assert split_bulk(order)[0] is order


def test_valid_order_has_no_errors():
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0)) == []


def test_valid_boundary_values_have_no_errors():
    for sku in ("ABCDEF", "ABCDEFGHIJKLMNOP", "ééééééé"):
        for quantity in (1, 250):
            for region in ("NA", "EU", "APAC", "LATAM"):
                for priority in (0, 1, 2):
                    order = Order("o", sku, quantity, region, priority)
                    assert validate_order(order) == [], order


def test_sku_length_bounds():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 characters
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"))  # 17 characters
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", None, 1, "NA"))


def test_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", None, "NA"))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_region_must_be_exact_member():
    for region in ("na", "XX", " EU", "", None):
        assert validate_order(Order("o", "ABC123", 1, region)), region


def test_priority_must_be_0_1_or_2():
    for priority in (-1, 3):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)), priority
    assert validate_order(Order("o", "ABC123", 1, "NA", None))


def test_wrong_types_are_rejected():
    assert validate_order(Order("o", 123456, 1, "NA"))
    assert validate_order(Order("o", "ABC123", "5", "NA"))
    assert validate_order(Order("o", "ABC123", 5.0, "NA"))
    assert validate_order(Order("o", "ABC123", True, "NA"))
    assert validate_order(Order("o", "ABC123", 5.5, "NA"))
    assert validate_order(Order("o", "ABC123", 1, 2))
    assert validate_order(Order("o", "ABC123", 1, "NA", "1"))


def test_errors_are_human_readable_strings():
    errors = validate_order(Order("o", "ABC", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_missing_attributes_are_reported():
    assert validate_order(object()) == [
        "sku is required",
        "quantity is required",
        "region is required",
        "priority is required",
    ]


def _db_accepts(values):
    """Insert one row into a copy of db/schema.sql; return True if it succeeds."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("row", *values),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def test_agrees_with_database_schema():
    skus = [
        "", "ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ",
        "ééééééé", "ÄÄÄÄÄÄÄÄÄÄÄÄÄÄÄÄ", " ABC123", None,
    ]
    quantities = [0, 1, 50, 250, 251, -1, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "XX", "", None]
    priorities = [-1, 0, 1, 2, 3, None]
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = Order("row", sku, quantity, region, priority)
                    app_accepts = not validate_order(order)
                    db_accepts = _db_accepts((sku, quantity, region, priority))
                    assert app_accepts == db_accepts, (sku, quantity, region, priority)
