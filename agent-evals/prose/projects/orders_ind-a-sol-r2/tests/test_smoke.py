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
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "EU", 1)) == []
    assert validate_order(Order("o3", " ab12 ", 50, "APAC", 2)) == []
    assert max_quantity() == 250
    assert validate_order(Order("o4", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM")) == []


def test_validate_order_rejects_invalid_fields():
    valid = Order("o1", "ABC123", 1, "NA")
    for field, invalid_values in {
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOPQ", None),
        "quantity": (0, max_quantity() + 1, None),
        "region": ("SA", "na", None),
        "priority": (-1, 3, None),
    }.items():
        for value in invalid_values:
            errors = validate_order(replace(valid, **{field: value}))
            assert len(errors) == 1, (field, value, errors)
            assert field in errors[0].lower()


def test_validate_order_reports_all_errors():
    assert len(validate_order(Order("o1", "", 0, "SA", 3))) == 4


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
