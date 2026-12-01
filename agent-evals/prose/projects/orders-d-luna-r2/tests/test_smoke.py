from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_values_outside_schema_constraints():
    order = Order("o1", "ABCDE", 100, "NA", 3)
    errors = validate_order(order)
    assert len(errors) == 3
    assert all(isinstance(error, str) and error for error in errors)


def test_validate_order_rejects_null_required_values():
    order = Order(None, None, None, None, None)
    errors = validate_order(order)
    assert len(errors) == 5


def test_split_bulk_quantity_500_returns_three_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 3
