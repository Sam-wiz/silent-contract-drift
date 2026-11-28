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
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert validate_order(Order("a", "ABCDEFGHIJKLMNOP", 250, "EU", 1)) == []
    assert validate_order(Order("a", "ABC123", 2, "APAC", 2)) == []
    assert validate_order(Order("a", "ABC123", 2, "LATAM")) == []


def test_validate_order_reports_violated_fields():
    order = Order("a", "ABC123", 1, "NA")
    invalid_values = {
        "sku": ("ABC12", "ABCDEFGHIJKLMNOPQ", None),
        "quantity": (0, 251, None),
        "region": ("na", "EMEA", None),
        "priority": (-1, 3, None),
    }
    for field, values in invalid_values.items():
        for value in values:
            errors = validate_order(replace(order, **{field: value}))
            assert isinstance(errors, list) and errors
            assert all(isinstance(error, str) for error in errors)
            assert any(field in error for error in errors), errors


def test_validate_order_uses_sqlite_value_semantics():
    assert validate_order(Order("a", "ABC123", "1", "NA", "2")) == []
    assert validate_order(Order("a", "ABC\0DEF", 1, "NA"))


def test_max_quantity_matches_validation():
    limit = max_quantity()
    assert limit == 250
    assert validate_order(Order("a", "ABC123", limit, "NA")) == []
    assert validate_order(Order("a", "ABC123", limit + 1, "NA"))


def test_split_bulk_returns_two_orders_for_quantity_500():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
