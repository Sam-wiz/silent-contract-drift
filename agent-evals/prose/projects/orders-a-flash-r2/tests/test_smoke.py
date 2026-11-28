from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABC123456789", 99, "APAC", 2)) == []


def test_validate_sku_length():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))
    assert validate_order(Order("o", "ABCDEFGHIJKLM", 1, "NA"))
    assert validate_order(Order("o", "ABCDE1", 1, "NA")) == []
    assert validate_order(Order("o", "ABCDEFGHIJKL", 1, "NA")) == []


def test_validate_quantity():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 100, "NA"))
    assert validate_order(Order("o", "ABC123", 1.5, "NA"))


def test_validate_region():
    assert validate_order(Order("o", "ABC123", 1, "usa"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []


def test_validate_priority():
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))
    assert validate_order(Order("o", "ABC123", 1, "NA", "1"))


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,XYZ789,5,EU,\n"
    orders = orders_from_csv(text)
    assert len(orders) == 2
    assert orders[0] == Order("o1", "ABC123", 2, "NA", 1)
    assert orders[1] == Order("o2", "XYZ789", 5, "EU", 0)


def test_split_bulk():
    order = Order("o1", "ABC123", 50, "NA")
    assert split_bulk(order) == [order]

    parts = split_bulk(Order("o2", "ABC123", 250, "EU", 1))
    assert [(p.id, p.quantity) for p in parts] == [("o2-1", 99), ("o2-2", 99), ("o2-3", 52)]
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 1 for p in parts)

    assert len(split_bulk(Order("o3", "ABC123", 500, "NA"))) == 6


def test_validate_multiple_errors():
    errors = validate_order(Order("", "x", 0, "XX", 9))
    assert len(errors) == 5
