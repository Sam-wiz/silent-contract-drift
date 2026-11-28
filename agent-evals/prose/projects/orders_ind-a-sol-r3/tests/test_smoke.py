from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_500_returns_two_orders():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("o3", " abc1 ", "2", "APAC", 1.0)) == []


def test_validate_order_returns_readable_errors():
    valid = Order("o1", "ABC123", 1, "NA")
    invalid_values = {
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOPQ", None, "ABCDE\0F"),
        "quantity": (0, max_quantity() + 1, None, "two"),
        "region": ("na", "EMEA", None),
        "priority": (-1, 3, 1.5, None),
    }
    for field, values in invalid_values.items():
        for value in values:
            errors = validate_order(replace(valid, **{field: value}))
            assert isinstance(errors, list)
            assert errors and all(isinstance(error, str) and error for error in errors)
            assert any(field in error for error in errors), (field, value, errors)
