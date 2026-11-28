from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_database_boundaries():
    assert validate_order(Order("o1", "123456", 1, "NA")) == []
    assert validate_order(Order("o2", "123456789012", 99, "APAC", 2)) == []
    # SQLite's TEXT and INTEGER affinity accepts these exactly as the schema does.
    assert validate_order(Order("o3", 123456, "1", "EU", "0")) == []


def test_validate_order_rejects_database_constraint_violations():
    invalid_orders = [
        Order("o", "12345", 1, "NA"),
        Order("o", "12345678901234567", 1, "NA"),
        Order("o", None, 1, "NA"),
        Order("o", "123456", 0, "NA"),
        Order("o", "123456", 251, "NA"),
        Order("o", "123456", None, "NA"),
        Order("o", "123456", 1, "MARS"),
        Order("o", "123456", 1, "NA", 3),
    ]
    for order in invalid_orders:
        errors = validate_order(order)
        assert errors and all(isinstance(error, str) for error in errors)


def test_split_bulk_500_units_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
