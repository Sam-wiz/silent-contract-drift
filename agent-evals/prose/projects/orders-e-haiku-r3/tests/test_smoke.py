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


def test_valid_order_has_no_errors():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "A" * 12, 99, "APAC", 2)) == []


def test_sku_length_bounds():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 chars
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # 17 chars
    assert validate_order(Order("o", "ABCDEF", 1, "NA")) == []  # 6 chars
    assert validate_order(Order("o", "A" * 16, 1, "NA")) == []  # 16 chars


def test_sku_length_is_checked_on_raw_value():
    # The DB sees the raw value, so padding counts toward the length.
    assert validate_order(Order("o", " ABCDE ", 1, "NA")) == []  # 7 raw chars
    assert validate_order(Order("o", " ABCD ", 1, "NA")) == []  # 6 raw chars
    assert validate_order(Order("o", "  ABC", 1, "NA"))  # 5 raw chars
    assert validate_order(Order("o", " A B ", 1, "NA"))  # 5 raw chars


def test_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 99, "NA")) == []
    assert validate_order(Order("o", "ABC123", 250, "NA")) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    assert validate_order(Order("o", "ABC123", 1, "na"))
    assert validate_order(Order("o", "ABC123", 1, "US"))
    assert validate_order(Order("o", "ABC123", 1, " EU"))


def test_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))


def test_null_required_fields_are_errors():
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", "ABC123", None, "NA"))
    assert validate_order(Order("o", "ABC123", 1, None))
    assert validate_order(Order("o", "ABC123", 1, "NA", None))


def test_bool_is_not_an_integer():
    assert validate_order(Order("o", "ABC123", True, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA", False))


def test_non_integer_quantity_is_rejected():
    # SQLite would store 5.5 or '5', but the Order type is int and the
    # schema's CHECK is meant as an integer range.
    assert validate_order(Order("o", "ABC123", 5.5, "NA"))
    assert validate_order(Order("o", "ABC123", "5", "NA"))


def test_errors_are_human_readable_and_collected():
    errors = validate_order(Order("o", "ABC", 0, "US", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    assert any("sku" in e for e in errors)
    assert any("quantity" in e for e in errors)
    assert any("region" in e for e in errors)
    assert any("priority" in e for e in errors)


def _db_accepts(row):
    db = sqlite3.connect(":memory:")
    try:
        db.executescript(SCHEMA.read_text())
        db.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", row)
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        db.close()


def test_matches_schema_over_grid():
    # Only type-correct values: SQLite's type coercion is deliberately not mirrored.
    skus = [None, "", "ABCDE", "ABCDEF", "A" * 16, "A" * 17, " ABCDE ", "  ABCDEF"]
    quantities = [None, 0, 1, 50, 250, 251]
    regions = [None, "NA", "EU", "APAC", "LATAM", "na", "US", ""]
    priorities = [None, 0, 1, 2, 3]
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = Order("o", sku, quantity, region, priority)
                    app_ok = validate_order(order) == []
                    db_ok = _db_accepts(("o", sku, quantity, region, priority))
                    assert app_ok == db_ok, (sku, quantity, region, priority, validate_order(order))


def _csv_raises(text):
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


def test_orders_from_csv_column_order_and_empty_priority():
    text = "region,priority,quantity,sku,id\nAPAC,,7,ABCDEF,o9\n"
    assert orders_from_csv(text) == [Order("o9", "ABCDEF", 7, "APAC", 0)]


def test_orders_from_csv_empty_and_header_only():
    assert orders_from_csv("") == []
    assert orders_from_csv("   \n") == []
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_header():
    assert _csv_raises("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert _csv_raises("id,sku,quantity,region,priority,extra\no1,ABC123,1,NA,0,x\n")


def test_orders_from_csv_rejects_bad_numbers_with_line_number():
    message = _csv_raises("id,sku,quantity,region,priority\no1,ABC123,1,NA,0\no2,ABC123,many,NA,0\n")
    assert message and "line 3" in message
    message = _csv_raises("id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n")
    assert message and "line 2" in message


def test_orders_from_csv_rejects_wrong_field_count():
    assert _csv_raises("id,sku,quantity,region,priority\no1,ABC123,1,NA\n")
    assert _csv_raises("id,sku,quantity,region,priority\no1,ABC123,1,NA,0,extra\n")


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o1", "ABC123", 250, "NA")
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order


def test_split_bulk_remainder_goes_last():
    parts = split_bulk(Order("big", "ABC123", 251, "EU", 2))
    assert [p.id for p in parts] == ["big-1", "big-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)


def test_split_bulk_exact_multiple_and_multi_chunk():
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 500, "NA"))] == [250, 250]
    assert [p.quantity for p in split_bulk(Order("o", "ABC123", 501, "NA"))] == [250, 250, 1]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_preserves_total_and_validates_clean():
    for quantity in (251, 499, 500, 501, 1000):
        order = Order("o", "ABC123", quantity, "LATAM")
        parts = split_bulk(order)
        assert sum(p.quantity for p in parts) == quantity
        assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_does_not_mutate_input():
    order = Order("o", "ABC123", 300, "NA")
    split_bulk(order)
    assert order == Order("o", "ABC123", 300, "NA")


def test_split_bulk_passes_non_integer_quantity_through():
    order = Order("o", "ABC123", "300", "NA")
    assert split_bulk(order) == [order]
