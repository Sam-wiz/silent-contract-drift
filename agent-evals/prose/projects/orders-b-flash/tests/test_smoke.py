from orders import Order, max_quantity, split_bulk, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABC123456789", 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABC123", 1, "EU", 0)) == []


def test_validate_rejects_bad_sku():
    assert validate_order(Order("o", "ABC12", 1, "NA"))
    assert validate_order(Order("o", "ABC1234567890", 1, "NA"))
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", 123456, 1, "NA"))


def test_validate_rejects_bad_quantity():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 100, "NA"))
    assert validate_order(Order("o", "ABC123", -1, "NA"))
    assert validate_order(Order("o", "ABC123", 1.5, "NA"))
    assert validate_order(Order("o", "ABC123", "2", "NA"))
    assert validate_order(Order("o", "ABC123", True, "NA"))


def test_validate_rejects_bad_region():
    assert validate_order(Order("o", "ABC123", 1, "US"))
    assert validate_order(Order("o", "ABC123", 1, "na"))
    assert validate_order(Order("o", "ABC123", 1, None))


def test_validate_rejects_bad_priority():
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))
    assert validate_order(Order("o", "ABC123", 1, "NA", "1"))
    assert validate_order(Order("o", "ABC123", 1, "NA", True))


def test_validate_rejects_missing_id():
    assert validate_order(Order(None, "ABC123", 1, "NA"))


def test_max_quantity():
    assert max_quantity() == 99


def test_split_bulk():
    fits = Order("o1", "ABC123", 50, "NA")
    assert split_bulk(fits) == [fits]

    parts = split_bulk(Order("o2", "ABC123", 250, "EU", 1))
    assert parts == [
        Order("o2-1", "ABC123", 99, "EU", 1),
        Order("o2-2", "ABC123", 99, "EU", 1),
        Order("o2-3", "ABC123", 52, "EU", 1),
    ]
    assert all(validate_order(p) == [] for p in parts)
    assert sum(p.quantity for p in parts) == 250


def test_split_bulk_500_count():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 6


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,DEF456,3,EU,\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 2, "NA", 1),
        Order("o2", "DEF456", 3, "EU", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
