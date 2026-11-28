from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_valid_order_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("o2", "ABC123DEF4567890", 250, "LATAM", 2)) == []
    assert validate_order(Order("o4", "ABC123", 99, "EU", 2)) == []
    assert validate_order(Order("o3", " ab!? ", 2, "APAC", 1)) == []


def test_invalid_order_fields():
    valid = Order("o1", "ABC123", 1, "NA")
    invalid_values = {
        "sku": ("ABC12", "ABC123DEF45678901", None),
        "quantity": (0, 251, None, 1.5),
        "region": ("na", "unknown", None),
        "priority": (-1, 3, None, 1.5),
    }
    for field, values in invalid_values.items():
        for value in values:
            errors = validate_order(replace(valid, **{field: value}))
            assert len(errors) == 1
            assert field in errors[0].lower()


def test_reports_all_invalid_fields():
    errors = validate_order(Order("o1", "", 0, "unknown", 3))
    assert len(errors) == 4


def test_split_bulk_500_returns_two_orders():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
