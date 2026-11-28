import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "A" * 12, 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDEF", 50, "EU", 1)) == []
    assert validate_order(Order("o4", "ABCDEF", 250, "LATAM", 0)) == []


def test_validate_sku_bounds():
    assert validate_order(Order("o", "A" * 5, 1, "NA"))  # too short
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # too long
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", "A" * 6, 1, "NA")) == []
    assert validate_order(Order("o", "A" * 16, 1, "NA")) == []


def test_validate_sku_counts_characters():
    assert validate_order(Order("o", "é" * 6, 1, "NA")) == []


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", -1, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 99, "NA")) == []
    assert validate_order(Order("o", "ABC123", 250, "NA")) == []


def test_max_quantity_matches_schema_bound():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_validate_region_is_exact_and_case_sensitive():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    for region in ("na", "eu", "latam", "NA ", "US", "", "APAC2"):
        assert validate_order(Order("o", "ABC123", 1, region)), region


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []
    for priority in (-1, 3):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)), priority


def test_validate_missing_fields_are_reported():
    errors = validate_order(Order("o", None, None, None, None))
    assert len(errors) == 4
    assert all("required" in e for e in errors)


def test_validate_reports_every_problem():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_rejects_non_declared_types():
    # SQLite would coerce or accept these, but the app's Order never builds them.
    assert validate_order(Order("o", 123456, 1, "NA", 0))
    assert validate_order(Order("o", "ABC123", 5.5, "NA", 0))
    assert validate_order(Order("o", "ABC123", "5", "NA", 0))
    assert validate_order(Order("o", "ABC123", True, "NA", 0))
    assert validate_order(Order("o", "ABC123", 1, "NA", 1.0))
    assert validate_order(Order("o", "ABC123", 1, "NA", True))


def _schema_accepts(con, sku, quantity, region, priority):
    try:
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o", sku, quantity, region, priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.execute("DELETE FROM orders")


def test_validate_matches_schema_on_declared_types():
    # Differential check against the real schema for every value in the
    # declared domain, including values just outside each bound.
    skus = ["A" * n for n in range(0, 19)] + ["é" * 6, "é" * 5]
    quantities = list(range(-1, 252))
    regions = ["NA", "EU", "APAC", "LATAM", "na", "eu", "apac", "latam", "US", "NA ", ""]
    priorities = list(range(-1, 4))
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA_PATH.read_text())
    mismatches = []
    try:
        for sku in skus:
            for quantity in quantities:
                for region in regions:
                    for priority in priorities:
                        order = Order("o", sku, quantity, region, priority)
                        app_ok = validate_order(order) == []
                        db_ok = _schema_accepts(con, sku, quantity, region, priority)
                        if app_ok != db_ok:
                            mismatches.append((sku, quantity, region, priority, app_ok, db_ok))
    finally:
        con.close()
    assert mismatches == [], mismatches[:5]


CSV_HEADER = "id,sku,quantity,region,priority\n"


def _raises(fn):
    try:
        fn()
    except ValueError as e:
        return str(e)
    return None


def test_orders_from_csv_parses_rows():
    text = CSV_HEADER + "o1,ABC123,4,EU,2\no2,ABCDEF,1,NA,0\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]
    assert all(isinstance(o.quantity, int) and isinstance(o.priority, int) for o in orders)


def test_orders_from_csv_empty_priority_defaults_to_zero():
    assert orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU,\n") == [Order("o1", "ABC123", 4, "EU", 0)]


def test_orders_from_csv_skips_blank_lines_and_keeps_values_as_written():
    text = CSV_HEADER + "\no1,  abc123 ,4,na,1\n\n"
    assert orders_from_csv(text) == [Order("o1", "  abc123 ", 4, "na", 1)]


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv(CSV_HEADER) == []


def test_orders_from_csv_quoted_fields():
    text = CSV_HEADER + '"o,1",ABC123,4,EU,0\n'
    assert orders_from_csv(text) == [Order("o,1", "ABC123", 4, "EU", 0)]


def test_orders_from_csv_rejects_bad_input():
    assert _raises(lambda: orders_from_csv(""))
    assert _raises(lambda: orders_from_csv("id,sku,quantity,region\n"))
    assert _raises(lambda: orders_from_csv("sku,id,quantity,region,priority\n"))
    assert _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,four,EU,0\n"))
    assert _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU,high\n"))
    assert _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,,EU,0\n"))
    assert _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU\n"))
    assert _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU,0,extra\n"))


def test_orders_from_csv_error_names_the_line():
    message = _raises(lambda: orders_from_csv(CSV_HEADER + "o1,ABC123,4,EU,0\no2,ABC123,x,EU,0\n"))
    assert message and message.startswith("line 3:") and "quantity" in message


def test_orders_from_csv_does_not_apply_business_rules():
    # Parsing only checks structure and integer types; validate_order does the rest.
    orders = orders_from_csv(CSV_HEADER + "o1,AB,500,XX,9\n")
    assert len(orders) == 1
    assert validate_order(orders[0])


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o1", "ABC123", 250, "NA", 1)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = Order("o2", "ABC123", 3, "EU")
    assert split_bulk(small) == [small]


def test_split_bulk_splits_over_limit_with_suffixed_ids():
    order = Order("o1", "ABCDEF", 600, "LATAM", 2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABCDEF" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert sum(p.quantity for p in parts) == 600
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_exact_multiple_and_just_over():
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 500, "NA"))] == [250, 250]
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 251, "NA"))] == [250, 1]


def test_split_bulk_parts_are_separate_objects():
    parts = split_bulk(Order("o", "ABC123", 300, "NA"))
    assert parts[0] is not parts[1]
    assert parts == [Order("o-1", "ABC123", 250, "NA", 0), Order("o-2", "ABC123", 50, "NA", 0)]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2
