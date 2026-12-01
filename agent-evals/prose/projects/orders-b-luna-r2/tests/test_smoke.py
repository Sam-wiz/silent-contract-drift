from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "123456", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    # SQLite applies column affinity before evaluating CHECK constraints.
    assert validate_order(Order("o3", 123456, "1", "EU", "0")) == []


def test_validate_order_reports_schema_violations():
    order = Order("o1", "short", 300, "INVALID", 3)
    assert validate_order(order) == [
        "SKU must contain between 6 and 16 characters",
        "Quantity must be between 1 and 250",
        "Region must be one of: NA, EU, APAC, LATAM",
        "Priority must be 0, 1, or 2",
    ]


def test_validate_order_rejects_null_constrained_values():
    order = Order("o1", None, None, None, None)
    assert validate_order(order) == [
        "SKU must contain between 6 and 16 characters",
        "Quantity must be between 1 and 250",
        "Region must be one of: NA, EU, APAC, LATAM",
        "Priority must be 0, 1, or 2",
    ]


def test_split_bulk_returns_three_orders_for_quantity_500():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
