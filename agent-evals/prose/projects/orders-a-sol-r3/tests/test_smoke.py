from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert validate_order(Order("b", "ABC1234567890123", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("c", " abc1 ", 1.5, "EU", 1)) == []
    assert validate_order(Order(None, 123456, "99", "EU", "2")) == []


def test_validate_order_reports_constraint_errors():
    cases = [
        (Order("a", "ABCDE", 1, "NA"), "SKU"),
        (Order("a", "ABC12345678901234", 1, "NA"), "SKU"),
        (Order("a", "ABCDE\x00Z", 1, "NA"), "SKU"),
        (Order("a", "ABC123", 0, "NA"), "Quantity"),
        (Order("a", "ABC123", max_quantity() + 1, "NA"), "Quantity"),
        (Order("a", "ABC123", 1, "na"), "Region"),
        (Order("a", "ABC123", 1, "NA", 3), "Priority"),
    ]
    for order, field in cases:
        errors = validate_order(order)
        assert errors and all(isinstance(error, str) for error in errors)
        assert any(field in error for error in errors), errors


def test_validate_order_rejects_null_required_fields():
    for field in ("sku", "quantity", "region", "priority"):
        order = Order("a", "ABC123", 1, "NA")
        setattr(order, field, None)
        assert validate_order(order) == [f"{field.capitalize()} is required."]
