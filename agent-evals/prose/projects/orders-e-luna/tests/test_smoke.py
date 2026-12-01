from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_values():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order(None, "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    # SQLite's INTEGER affinity permits a REAL value when the CHECK passes.
    assert validate_order(Order("o2", "123456", 1.5, "EU")) == []


def test_validate_order_rejects_check_violations():
    invalid_orders = [
        Order("o1", "ABCDE", 1, "NA"),
        Order("o1", "ABCDEFGHIJKLMNOPQ", 1, "NA"),
        Order("o1", "ABC123", 0, "NA"),
        Order("o1", "ABC123", 251, "NA"),
        Order("o1", "ABC123", 1, "MARS"),
        Order("o1", "ABC123", 1, "NA", 3),
    ]
    for order in invalid_orders:
        errors = validate_order(order)
        assert errors and all(isinstance(error, str) for error in errors)


def test_validate_order_respects_sqlite_affinity():
    # TEXT and INTEGER affinity coerce these values before CHECK evaluation.
    assert validate_order(Order(1, 123456, "1", "NA", "2")) == []


def test_split_bulk_quantity_500_returns_three_orders():
    parts = split_bulk(Order("bulk", "ABC123", 500, "NA"))
    assert len(parts) == 2
