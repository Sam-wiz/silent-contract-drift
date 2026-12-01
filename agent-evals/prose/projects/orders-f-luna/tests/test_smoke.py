from orders import Order
from orders.validate import split_bulk, validate_order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_schema_violations():
    invalid_orders = [
        Order("o1", "ABCDE", 1, "NA"),       # SKU too short
        Order("o2", "ABCDEFGHIJKLMNOPQ", 1, "NA"),  # SKU too long
        Order("o3", "ABC123", 0, "NA"),
        Order("o4", "ABC123", 100, "NA"),
        Order("o5", "ABC123", 1, "UNKNOWN"),
        Order("o6", "ABC123", 1, "EU", 3),
        Order("o7", None, 1, "NA"),
        Order("o8", "ABC123", None, "NA"),
        Order("o9", "ABC123", 1, None),
    ]
    for order in invalid_orders:
        errors = validate_order(order)
        assert errors and all(isinstance(error, str) for error in errors)


def test_validate_order_matches_sqlite_type_affinity():
    # SQLite's TEXT affinity converts this value before evaluating length().
    assert validate_order(Order("o1", 123456, 1, "NA")) == []


def test_split_bulk_500_quantity_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
