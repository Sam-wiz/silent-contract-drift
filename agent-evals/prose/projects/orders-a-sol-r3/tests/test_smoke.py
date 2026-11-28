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
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("b", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("c", "ABC123", 50, "APAC", 1)) == []


def test_validate_order_reports_schema_violations():
    valid = Order("a", "ABC123", 1, "NA")
    invalid_values = {
        "sku": ("ABC12", "ABCDEFGHIJKLMNOPQ", None),
        "quantity": (0, max_quantity() + 1, None),
        "region": ("na", "EMEA", None),
        "priority": (-1, 3, None),
    }
    for field, values in invalid_values.items():
        for value in values:
            errors = validate_order(replace(valid, **{field: value}))
            assert isinstance(errors, list) and errors
            assert all(isinstance(error, str) and field in error for error in errors)
