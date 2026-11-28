import itertools
import re
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import REGIONS, max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()


def _valid(**overrides):
    fields = dict(id="o1", sku="ABCDEF", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(conn, order):
    conn.execute("DELETE FROM orders")
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
    except sqlite3.IntegrityError:
        return False
    return True


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_order():
    assert validate_order(_valid()) == []


def test_validate_sku_length_boundaries():
    assert validate_order(_valid(sku="A" * 5)) != []
    assert validate_order(_valid(sku="A" * 6)) == []
    assert validate_order(_valid(sku="A" * 16)) == []
    assert validate_order(_valid(sku="A" * 17)) != []


def test_validate_quantity_boundaries():
    assert validate_order(_valid(quantity=0)) != []
    assert validate_order(_valid(quantity=1)) == []
    assert validate_order(_valid(quantity=250)) == []
    assert validate_order(_valid(quantity=251)) != []


def test_max_quantity_matches_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    assert max_quantity() == 250
    assert _db_accepts(conn, _valid(quantity=max_quantity()))
    assert not _db_accepts(conn, _valid(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _valid(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order


def test_split_bulk_splits_over_limit():
    order = _valid(id="b1", sku="BULK01", quantity=600, region="LATAM", priority=2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["b1-1", "b1-2", "b1-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for p in parts:
        assert (p.sku, p.region, p.priority) == ("BULK01", "LATAM", 2)
        assert validate_order(p) == []


def test_split_bulk_boundary_quantities():
    assert [p.quantity for p in split_bulk(_valid(quantity=251))] == [250, 1]
    assert [p.quantity for p in split_bulk(_valid(quantity=500))] == [250, 250]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_valid(quantity=500))) == 2


def test_split_bulk_parts_accepted_by_database():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    for qty in (251, 500, 777):
        for part in split_bulk(_valid(quantity=qty)):
            assert _db_accepts(conn, part), part


def test_regions_match_schema_check():
    match = re.search(r"region\s+TEXT.*?CHECK \(region IN \((.*?)\)\)", SCHEMA, re.S)
    schema_regions = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == schema_regions


def test_validate_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_valid(region=region)) == []
    for region in ("na", "EU ", "XX", "", "latam"):
        assert validate_order(_valid(region=region)) != []


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_valid(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_valid(priority=priority)) != []


def test_validate_required_fields_reported():
    errors = validate_order(_valid(sku=None, quantity=None, region=None, priority=None))
    assert len(errors) == 4
    assert all("required" in e for e in errors)


def test_validate_rejects_wrong_types():
    assert validate_order(_valid(sku=123456)) != []
    assert validate_order(_valid(quantity="5")) != []
    assert validate_order(_valid(quantity=1.5)) != []
    assert validate_order(_valid(priority=1.0)) != []


def test_validate_bool_is_int_as_in_sqlite():
    assert validate_order(_valid(quantity=True)) == []
    assert validate_order(_valid(quantity=False)) != []


def test_validate_sku_length_counts_characters_before_nul():
    # SQLite's length() stops at the first NUL, so these match the database.
    assert validate_order(_valid(sku="ABCDEF\x00XXXXXXXXXX")) == []
    assert validate_order(_valid(sku="AB\x00CDEFGH")) != []
    assert validate_order(_valid(sku="Ä" * 6)) == []
    assert validate_order(_valid(sku="Ä" * 17)) != []


HEADER = "id,sku,quantity,region,priority\n"


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(HEADER + 'o1,ABC123,4,EU,\n"o2",ABCDEF,7,NA,2\n')
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 0),
        Order("o2", "ABCDEF", 7, "NA", 2),
    ]


def test_orders_from_csv_keeps_text_exact():
    (order,) = orders_from_csv(HEADER + " o 1 ,abc123 ,3,na,1\n")
    assert order == Order(" o 1 ", "abc123 ", 3, "na", 1)
    assert validate_order(order) != []


def test_orders_from_csv_accepts_any_column_order():
    orders = orders_from_csv("region,priority,id,quantity,sku\nEU,1,o1,4,ABC123\n")
    assert orders == [Order("o1", "ABC123", 4, "EU", 1)]


def test_orders_from_csv_empty_and_header_only():
    assert orders_from_csv("") == []
    assert orders_from_csv(HEADER) == []


def test_orders_from_csv_rejects_bad_header():
    for text in ("id,sku,quantity,region\no1,ABC123,4,EU\n",
                 "id,sku,quantity,region,priority,extra\n",
                 "id,sku,quantity,region,priority,priority\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for header in {text!r}")


def test_orders_from_csv_rejects_non_integer_fields():
    for row in ("o1,ABC123,four,EU,0", "o1,ABC123,4,EU,1.5"):
        try:
            orders_from_csv(HEADER + row + "\n")
        except ValueError as exc:
            assert "line 2" in str(exc)
            continue
        raise AssertionError(f"expected ValueError for {row!r}")


def test_validate_matches_database_schema():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    skus = ["ABCDEF", "ABCDE", "A" * 16, "A" * 17, "", None, "Ä" * 6,
            "Ä" * 17, "ABCDEF\x00XXXXXXXXXX", "AB\x00CDEFGH",
            "é́́́́́", " ABCDEF ", "ABC  D"]
    quantities = [None, -1, 0, 1, 2, 98, 99, 100, 249, 250, 251, True, False]
    regions = [None, "NA", "EU", "APAC", "LATAM", "na", "EU ", "XX", ""]
    priorities = [None, -1, 0, 1, 2, 3]
    checked = 0
    for sku, qty, region, prio in itertools.product(skus, quantities, regions, priorities):
        order = _valid(sku=sku, quantity=qty, region=region, priority=prio)
        db_ok = _db_accepts(conn, order)
        app_ok = validate_order(order) == []
        assert app_ok == db_ok, (sku, qty, region, prio, validate_order(order))
        checked += 1
    assert checked == len(skus) * len(quantities) * len(regions) * len(priorities)
