from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    parsed = orders_from_csv(
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,2,NA,0\n"
        "o2,XYZ789,4,EU,2\n"
    )
    assert parsed == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o2", "XYZ789", 4, "EU", 2),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_validate_order_accepts_database_boundaries():
    assert validate_order(Order("o1", "123456", 1, "NA")) == []
    assert validate_order(Order("o2", "1234567890123456", 250, "LATAM", 2)) == []
    # SQLite integer affinity stores an integral real value as an integer.
    assert validate_order(Order("o3", "ABC123", 1.0, "EU", 2.0)) == []


def test_validate_order_rejects_database_constraint_violations():
    assert validate_order(Order("o", "12345", 1, "NA"))
    assert validate_order(Order("o", "12345678901234567", 1, "NA"))
    assert validate_order(Order("o", "123456", 0, "NA"))
    assert validate_order(Order("o", "123456", 251, "NA"))
    assert validate_order(Order("o", "123456", 1.5, "NA"))
    assert validate_order(Order("o", "123456", 1, "OTHER"))
    assert validate_order(Order("o", "123456", 1, "NA", 3))


def test_validate_order_rejects_null_required_values():
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", "123456", None, "NA"))
    assert validate_order(Order("o", "123456", 1, None))
    assert validate_order(Order("o", "123456", 1, "NA", None))


def test_split_bulk_returns_two_orders_for_quantity_500():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


