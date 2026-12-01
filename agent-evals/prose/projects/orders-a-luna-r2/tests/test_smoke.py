from orders import Order
from orders import validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validation_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []


def test_validation_rejects_each_schema_check():
    invalid_orders = [
        (Order("o", "ABCDE", 1, "NA"), "sku"),
        (Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"), "sku"),
        (Order("o", "ABC123", 0, "NA"), "quantity"),
        (Order("o", "ABC123", 251, "NA"), "quantity"),
        (Order("o", "ABC123", 1, "UNKNOWN"), "region"),
        (Order("o", "ABC123", 1, "NA", 3), "priority"),
    ]
    for order, field in invalid_orders:
        errors = validate_order(order)
        assert errors and field in errors[0]


def test_validation_rejects_null_required_fields():
    for field in ("sku", "quantity", "region", "priority"):
        order = Order("o", "ABC123", 1, "NA")
        setattr(order, field, None)
        errors = validate_order(order)
        assert errors and field in errors[0]


def test_validation_follows_sqlite_affinity_and_primary_key_rules():
    assert validate_order(Order(None, "123456", "1", "NA", "2")) == []
    assert validate_order(Order("o", "ABC123", True, "NA", False)) == []


def test_split_bulk_500_units_returns_two_orders():
    orders = split_bulk(Order("bulk", "ABC123", 500, "NA"))
    assert len(orders) == 2
