import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(sku="ABC123", quantity=1, region="NA", priority=0):
    return Order("o1", sku, quantity, region, priority)


def _db_accepts(sku, quantity, region, priority):
    """Insert one row into an in-memory copy of db/schema.sql; True if accepted."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o1", sku, quantity, region, priority),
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


HEADER = "id,sku,quantity,region,priority\n"


def _raises(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    return None


def test_csv_parses_rows():
    orders = orders_from_csv(HEADER + "o1,ABC123,4,EU,2\no2,ABCDEF,1,NA,0\n")
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]


def test_csv_empty_priority_uses_default():
    assert orders_from_csv(HEADER + "o1,ABC123,4,EU,\n")[0].priority == 0


def test_csv_keeps_raw_text_and_skips_blank_lines():
    orders = orders_from_csv(HEADER + "o1,  abc12 ,4,EU,0\n\no2,ABC123,1,NA,0\n")
    assert orders[0].sku == "  abc12 "
    assert len(orders) == 2


def test_csv_header_only_and_empty():
    assert orders_from_csv(HEADER) == []
    assert _raises("") is not None


def test_csv_rejects_bad_header():
    assert "header" in _raises("id,sku,quantity,region\no1,ABC123,4,EU\n")
    assert "header" in _raises("sku,id,quantity,region,priority\n")


def test_csv_rejects_wrong_field_count_with_line_number():
    message = _raises(HEADER + "o1,ABC123,4,EU,0\no2,ABC123,4,EU\n")
    assert "line 3" in message and "expected 5" in message


def test_csv_rejects_non_integer_numbers_with_line_number():
    assert "line 2" in _raises(HEADER + "o1,ABC123,four,EU,0\n")
    assert "line 2" in _raises(HEADER + "o1,ABC123,4,EU,high\n")


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_sku_length_bounds():
    assert validate_order(_order(sku="A" * 5)) != []
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 17)) != []


def test_validate_sku_is_not_normalized():
    # Raw length is 7 (valid); normalized "ABC12" would be 5 (invalid).
    # The database stores the raw value, so the raw value is what is checked.
    assert validate_order(_order(sku="  abc12")) == []


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=99)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-5)) != []


def test_max_quantity_matches_schema_and_database():
    limit = max_quantity()
    assert limit == 250
    assert validate_order(_order(quantity=limit)) == []
    assert validate_order(_order(quantity=limit + 1)) != []
    assert _db_accepts("ABC123", limit, "NA", 0)
    assert not _db_accepts("ABC123", limit + 1, "NA", 0)


def test_split_bulk_returns_same_order_when_it_fits():
    for quantity in (1, 250):
        order = _order(quantity=quantity)
        result = split_bulk(order)
        assert len(result) == 1 and result[0] is order


def test_split_bulk_splits_over_limit():
    order = Order("o1", "ABC123", 501, "EU", 2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in pieces] == [250, 250, 1]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in pieces)
    assert sum(p.quantity for p in pieces) == 501
    for piece in pieces:
        assert validate_order(piece) == []
        assert _db_accepts(piece.sku, piece.quantity, piece.region, piece.priority)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_exact_multiple_and_just_over():
    assert [p.quantity for p in split_bulk(_order(quantity=500))] == [250, 250]
    assert [p.quantity for p in split_bulk(_order(quantity=251))] == [250, 1]


def test_split_bulk_leaves_non_integer_quantity_for_validation():
    order = _order(quantity=5.5)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order


def test_validate_region_enum():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "US", "APAC ", "latam", "", None):
        assert validate_order(_order(region=region)) != [], region


def test_validate_priority_enum():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3, None):
        assert validate_order(_order(priority=priority)) != [], priority


def test_validate_rejects_wrong_types():
    assert validate_order(_order(sku=123456)) != []
    assert validate_order(_order(quantity="5")) != []
    assert validate_order(_order(quantity=5.0)) != []
    assert validate_order(_order(quantity=True)) != []
    assert validate_order(_order(quantity=None)) != []


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database():
    # Differential check: over every in-domain value combination the app
    # validator and the schema's CHECK constraints must agree exactly.
    skus = ["A" * n for n in range(4, 19)] + ["  ABC12", "ABC12  "]
    quantities = range(-1, 253)
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", ""]
    priorities = range(-1, 4)
    for sku, quantity, region, priority in itertools.product(
        skus, quantities, regions, priorities
    ):
        app_ok = validate_order(_order(sku, quantity, region, priority)) == []
        db_ok = _db_accepts(sku, quantity, region, priority)
        assert app_ok == db_ok, (sku, quantity, region, priority, app_ok, db_ok)
