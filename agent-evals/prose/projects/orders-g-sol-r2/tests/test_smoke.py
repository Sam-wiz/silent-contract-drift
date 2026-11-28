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
    assert max_quantity() == 250
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 1)) == []
    assert validate_order(Order("o3", " abc1 ", 5, "APAC", 2)) == []
    assert validate_order(Order("o4", "ABC123", 5, "EU")) == []


def test_validate_order_rejects_schema_violations():
    order = Order("o1", "ABC123", 1, "NA")
    invalid_values = {
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOPQ", None),
        "quantity": (0, 251, None),
        "region": ("na", "MEA", None),
        "priority": (-1, 3, None),
    }
    for field, values in invalid_values.items():
        for value in values:
            errors = validate_order(replace(order, **{field: value}))
            assert len(errors) == 1, (field, value, errors)
            assert field in errors[0].lower()


def test_validate_order_reports_multiple_violations():
    errors = validate_order(Order("o1", "", 0, "", 3))
    assert len(errors) == 4


def test_split_bulk_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
