from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNO", 250, "LATAM", 2)) == []


def test_max_quantity():
    assert max_quantity() == 250


def test_validate_order_rejects_bad_sku():
    assert validate_order(Order("o", "ABC12", 1, "NA"))
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"))
    assert validate_order(Order("o", "", 1, "NA"))


def test_validate_order_rejects_bad_quantity():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", "5", "NA"))


def test_split_bulk():
    small = Order("o1", "ABC123", 10, "NA")
    assert split_bulk(small) == [small]
    parts = split_bulk(Order("big", "ABC123", 251, "EU", 2))
    assert [p.id for p in parts] == ["big-1", "big-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("huge", "ABC123", 500, "NA"))) == 2


def test_validate_order_rejects_bad_region_and_priority():
    assert validate_order(Order("o", "ABC123", 1, "SA"))
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,DEF456,5,EU\n"
    orders = orders_from_csv(text)
    assert len(orders) == 2
    assert orders[0] == Order("o1", "ABC123", 2, "NA", 1)
    assert orders[1] == Order("o2", "DEF456", 5, "EU", 0)
