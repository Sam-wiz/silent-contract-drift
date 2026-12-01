from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "abc123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("o3", " ABC1 ", 1, "APAC", 1)) == []


def test_validate_order_uses_sqlite_value_semantics():
    assert validate_order(Order(None, b"ABC123", "2", "EU", "1")) == []
    assert validate_order(Order("", "ABC123\x00suffix", 1.5, "EU")) == []


def test_validate_order_reports_schema_violations():
    valid = Order("o1", "ABC123", 1, "NA")
    cases = [
        ("sku", "ABCDE", "sku"),
        ("sku", "ABCDEFGHIJKLMNOPQ", "sku"),
        ("sku", "ABC\x00DEF", "sku"),
        ("quantity", 0, "quantity"),
        ("quantity", max_quantity() + 1, "quantity"),
        ("quantity", "many", "quantity"),
        ("region", "eu", "region"),
        ("priority", 3, "priority"),
        ("priority", 1.5, "priority"),
    ]
    for field, value, expected in cases:
        errors = validate_order(replace(valid, **{field: value}))
        assert errors and any(expected in error.lower() for error in errors)
    for field in ("sku", "quantity", "region", "priority"):
        errors = validate_order(replace(valid, **{field: None}))
        assert errors and any(field in error.lower() for error in errors)
