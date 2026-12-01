from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o1", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert validate_order(Order("o2", " abc1 ", 50, "APAC", 1)) == []


def test_validate_order_reports_invalid_fields():
    order = Order("o1", "ABC123", 1, "NA")
    for field, invalid_values in {
        "sku": (None, "ABCDE", "ABCDEFGHIJKLMNOPQ", "ABC\0DEF"),
        "quantity": (None, 0, 251),
        "region": (None, "na", "EU ", "SA"),
        "priority": (None, -1, 3, 1.5),
    }.items():
        for value in invalid_values:
            errors = validate_order(replace(order, **{field: value}))
            assert isinstance(errors, list) and errors
            assert all(isinstance(error, str) and error for error in errors)
            assert any(field in error for error in errors)


def test_validate_order_preserves_sqlite_affinity():
    assert validate_order(Order(None, 123456, "1", "NA", "2")) == []
    assert validate_order(Order("o1", "ABC123", 1.5, "NA")) == []


def test_max_quantity_matches_validator():
    limit = max_quantity()
    order = Order("o1", "ABC123", limit, "EU")
    assert validate_order(order) == []
    assert validate_order(replace(order, quantity=limit + 1))


def test_split_bulk_returns_two_orders_for_quantity_500():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
