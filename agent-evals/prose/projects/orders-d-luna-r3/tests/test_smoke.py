from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_string_representations():
    order = Order("o1", "ABC123", 2, "NA")
    assert str(order) == "Order o1: ABC123 × 2 (NA, priority 0)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=2, region='NA', priority=0)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,XYZ789,3,EU,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "NA", 1),
        Order("o2", "XYZ789", 3, "EU", 0),
    ]


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_matches_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDE", 1, "NA"))
    assert validate_order(Order("o4", "ABCDEFGHIJKLMNOPQ", 1, "NA"))
    assert validate_order(Order("o5", "ABC123", 0, "NA"))
    assert validate_order(Order("o6", "ABC123", 251, "NA"))
    assert validate_order(Order("o7", "ABC123", 1, "LATAM")) == []
    assert validate_order(Order("o8", "ABC123", 1, "NA", 3))


def test_validate_order_uses_sqlite_affinity():
    # INTEGER affinity stores a numeric string as an integer, just as the DB does.
    assert validate_order(Order("o1", "ABC123", "2", "NA", "1")) == []
