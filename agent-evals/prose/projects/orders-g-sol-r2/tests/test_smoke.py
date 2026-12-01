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
    assert validate_order(Order("", " abc1 ", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 1)) == []
    assert validate_order(Order("o3", "éééééé", 50, "APAC", 2)) == []


def test_validate_order_reports_constraint_failures():
    valid = Order("o1", "ABC123", 1, "NA")
    cases = {
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOPQ", None),
        "quantity": (0, 251, None),
        "region": ("na", "EU ", None),
        "priority": (-1, 3, None),
    }
    for field, values in cases.items():
        for value in values:
            errors = validate_order(replace(valid, **{field: value}))
            assert isinstance(errors, list) and errors
            assert all(isinstance(error, str) and error for error in errors)
            assert any(field in error.lower() for error in errors)


def test_max_quantity_matches_schema_boundary():
    order = Order("o1", "ABC123", max_quantity(), "EU")
    assert validate_order(order) == []
    assert validate_order(replace(order, quantity=order.quantity + 1)) == [
        f"Quantity must be between 1 and {max_quantity()}."
    ]


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_uses_sqlite_value_semantics():
    assert validate_order(Order(None, "ABC123", "99", "NA", "2")) == []
    assert validate_order(Order("o1", "ABC123", 1.5, "NA")) == []
    assert validate_order(Order("o1", "ABC\x00123", 1, "NA"))
    assert validate_order(Order("o1", "ABC123", [], "NA"))
