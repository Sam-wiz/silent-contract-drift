import sqlite3
from pathlib import Path

from orders import Order, validate_order
import re

from orders.validate import REGIONS, max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_repr_and_str():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert str(order) == "Order o1: 4 x ABC123 (EU, priority 2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _raises(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    return None


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,ABCDEF,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_column_order():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    text = "priority,region,quantity,sku,id\n1,APAC,7,ABC123,o9\n"
    assert orders_from_csv(text) == [Order("o9", "ABC123", 7, "APAC", 1)]


def test_orders_from_csv_does_not_validate_or_normalize():
    # Parsing only: out-of-range values and raw SKUs pass through unchanged.
    orders = orders_from_csv("id,sku,quantity,region,priority\no1, abc ,500,US,9\n")
    assert orders == [Order("o1", " abc ", 500, "US", 9)]


def test_orders_from_csv_rejects_bad_input():
    assert "header" in _raises("")
    assert "header" in _raises("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert "header" in _raises("id,sku,quantity,region,priority,extra\n")
    assert "line 2" in _raises("id,sku,quantity,region,priority\no1,ABC123,x,NA,0\n")
    assert "line 3" in _raises("id,sku,quantity,region,priority\no1,ABC123,1,NA,0\no2,ABC123,1,NA,\n")
    assert "line 2" in _raises("id,sku,quantity,region,priority\no1,ABC123,1,NA\n")
    assert "line 2" in _raises("id,sku,quantity,region,priority\no1,ABC123,1,NA,0,extra\n")


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    # Boundaries: SKU length 6 and 16, quantity 250, every region and priority.
    assert validate_order(Order("o2", "ABCDEF", 250, "EU", 2)) == []
    assert validate_order(Order("o3", "A" * 16, 1, "APAC", 1)) == []
    assert validate_order(Order("o4", "ABC123", 1, "LATAM", 0)) == []


def test_regions_match_schema():
    match = re.search(r"region\s+TEXT.*?CHECK \(region IN \(([^)]*)\)\)", SCHEMA)
    assert match, "region CHECK not found in schema"
    schema_regions = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == schema_regions


def test_max_quantity_matches_schema():
    # The database accepts exactly max_quantity() and rejects one more.
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    assert max_quantity() == 250
    assert _db_accepts(con, "ABC123", max_quantity(), "NA", 0)
    assert not _db_accepts(con, "ABC123", max_quantity() + 1, "NA", 0)
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))
    con.close()


def test_split_bulk_returns_fitting_orders_unchanged():
    small = Order("o1", "ABC123", 250, "NA", 1)
    result = split_bulk(small)
    assert len(result) == 1 and result[0] is small
    invalid = Order("o2", "ABC123", 0, "NA")
    assert split_bulk(invalid)[0] is invalid


def test_split_bulk_splits_over_limit():
    order = Order("o1", "ABC123", 251, "EU", 2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o1-1", "o1-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)
    assert total_units(parts) == 251
    assert order == Order("o1", "ABC123", 251, "EU", 2)  # input untouched

    parts = split_bulk(Order("o2", "ABC123", 501, "NA"))
    assert [p.quantity for p in parts] == [250, 250, 1]
    assert [p.id for p in parts] == ["o2-1", "o2-2", "o2-3"]
    assert [p.quantity for p in split_bulk(Order("o3", "ABC123", 500, "NA"))] == [250, 250]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 2


def test_split_bulk_pieces_are_accepted_by_database():
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    for order in (Order("big", "ABC123", 1000, "LATAM", 1), Order("edge", "ABC123", 251, "NA")):
        for part in split_bulk(order):
            assert validate_order(part) == [], part
            con.execute(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                (part.id, part.sku, part.quantity, part.region, part.priority),
            )
    assert con.execute("SELECT COUNT(*), SUM(quantity) FROM orders").fetchone() == (6, 1251)
    con.close()


def test_validate_does_not_normalize():
    # The database stores the raw SKU, so padding and lowercase are accepted as-is.
    assert validate_order(Order("o1", " abc123 ", 1, "NA")) == []
    assert validate_order(Order("o1", "abc123", 1, "NA")) == []


def test_validate_rejects_each_rule():
    cases = {
        "sku": [Order("o", "ABC12", 1, "NA"), Order("o", "A" * 17, 1, "NA"), Order("o", "", 1, "NA")],
        "quantity": [Order("o", "ABC123", 0, "NA"), Order("o", "ABC123", 251, "NA"), Order("o", "ABC123", -1, "NA")],
        "region": [Order("o", "ABC123", 1, "na"), Order("o", "ABC123", 1, "US"), Order("o", "ABC123", 1, "")],
        "priority": [Order("o", "ABC123", 1, "NA", 3), Order("o", "ABC123", 1, "NA", -1)],
    }
    for field, orders in cases.items():
        for order in orders:
            errors = validate_order(order)
            assert len(errors) == 1, (field, order, errors)
            assert field in errors[0], (field, errors)


def test_validate_reports_every_error():
    errors = validate_order(Order("o", "X", 0, "US", 3))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_rejects_null_fields():
    assert validate_order(Order("o", None, 1, "NA", 0))
    assert validate_order(Order("o", "ABC123", None, "NA", 0))
    assert validate_order(Order("o", "ABC123", 1, None, 0))
    assert validate_order(Order("o", "ABC123", 1, "NA", None))


def _db_accepts(con, sku, quantity, region, priority):
    try:
        con.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ("o", sku, quantity, region, priority))
    except (sqlite3.Error, OverflowError):
        return False
    finally:
        con.rollback()
    return True


def test_validate_matches_database():
    # Ground truth: the real schema in an in-memory SQLite database.
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    skus = ["", "ABC12", "ABC123", "abc123", " ABC123 ", "A" * 16, "A" * 17, "ÄÖÜÄÖÜ", None]
    quantities = [0, 1, 50, 250, 251, -1, 2**70, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", "", "NA ", None]
    priorities = [-1, 0, 1, 2, 3, None]
    mismatches = []
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    db_ok = _db_accepts(con, sku, quantity, region, priority)
                    app_ok = validate_order(Order("o", sku, quantity, region, priority)) == []
                    if db_ok != app_ok:
                        mismatches.append((sku, quantity, region, priority, db_ok, app_ok))
    con.close()
    assert not mismatches, mismatches[:10]


def test_validate_rejects_non_integer_types_the_database_accepts():
    # SQLite's type affinity would store these; the app rejects them on purpose.
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA)
    departures = [
        (("ABC123", True, "NA", 0), "quantity"),  # bool stored as 1
        (("ABC123", 5.5, "NA", 0), "quantity"),   # float stored as REAL
        (("ABC123", 5, "NA", True), "priority"),  # bool stored as 1
        ((123456, 5, "NA", 0), "sku"),            # integer stored as text
    ]
    for (sku, quantity, region, priority), field in departures:
        assert _db_accepts(con, sku, quantity, region, priority), field
        errors = validate_order(Order("o", sku, quantity, region, priority))
        assert errors and field in errors[0], (field, errors)
    con.close()
