from orders import Order
from orders.validate import split_bulk, validate_order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0)) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_each_schema_constraint():
    errors = validate_order(Order("o1", "short", 0, "US", 3))
    assert len(errors) == 4
    assert all(isinstance(error, str) and error for error in errors)


def test_validate_order_handles_missing_values():
    order = Order("o1", None, None, None, None)
    assert len(validate_order(order)) == 4


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 2
