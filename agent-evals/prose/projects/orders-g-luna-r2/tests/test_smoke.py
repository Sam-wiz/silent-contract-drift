from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_values():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    # SQLite applies INTEGER affinity before checking these values.
    assert validate_order(Order("o3", "123456", "1", "EU", "2")) == []
    # A rowid table permits NULL in a TEXT PRIMARY KEY.
    assert validate_order(Order(None, "ABC123", 1, "NA")) == []


def test_validate_order_rejects_schema_violations():
    cases = [
        (Order("o", "ABCDE", 1, "NA"), "sku"),
        (Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"), "sku"),
        (Order("o", None, 1, "NA"), "sku"),
        (Order("o", "ABC123", 0, "NA"), "quantity"),
        (Order("o", "ABC123", 251, "NA"), "quantity"),
        (Order("o", "ABC123", None, "NA"), "quantity"),
        (Order("o", "ABC123", 1, "INVALID"), "region"),
        (Order("o", "ABC123", 1, None), "region"),
        (Order("o", "ABC123", 1, "NA", -1), "priority"),
        (Order("o", "ABC123", 1, "NA", 3), "priority"),
    ]
    for order, field in cases:
        errors = validate_order(order)
        assert errors and any(error.startswith(field + ":") for error in errors)


def test_max_quantity():
    assert max_quantity() == 250


def test_split_bulk_500_quantity_has_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
