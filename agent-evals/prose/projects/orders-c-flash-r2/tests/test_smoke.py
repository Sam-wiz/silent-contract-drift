from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_schema_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABC1234567", 99, "EU", priority=2)) == []
    assert validate_order(Order("o3", "ABC123", 50, "APAC", priority=0)) == []
    assert validate_order(Order("o4", "ABC1234567890123", 250, "LATAM")) == []


def test_max_quantity():
    assert max_quantity() == 250


def test_split_bulk():
    fits = Order("o1", "ABC123", 250, "NA")
    assert split_bulk(fits) == [fits]
    parts = split_bulk(Order("o2", "ABC123", 600, "EU", priority=1))
    assert parts == [
        Order("o2-1", "ABC123", 250, "EU", 1),
        Order("o2-2", "ABC123", 250, "EU", 1),
        Order("o2-3", "ABC123", 100, "EU", 1),
    ]
    assert all(validate_order(p) == [] for p in parts)
    assert len(split_bulk(Order("o3", "ABC123", 500, "NA"))) == 2


def test_validate_rejects_schema_invalid():
    assert validate_order(Order("o1", "ABC12", 1, "NA"))          # sku too short
    assert validate_order(Order("o1", "ABC12345678901234", 1, "NA"))  # sku too long
    assert validate_order(Order("o1", "ABC123", 0, "NA"))         # quantity low
    assert validate_order(Order("o1", "ABC123", 251, "NA"))       # quantity high
    assert validate_order(Order("o1", "ABC123", 1, "SA"))         # bad region
    assert validate_order(Order("o1", "ABC123", 1, "NA", priority=3))
    assert validate_order(Order("o1", "ABC123", 1.5, "NA"))       # non-integer quantity


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,DEF456,3,EU,\n"
    orders = orders_from_csv(text)
    assert orders == [Order("o1", "ABC123", 2, "NA", 1), Order("o2", "DEF456", 3, "EU", 0)]
