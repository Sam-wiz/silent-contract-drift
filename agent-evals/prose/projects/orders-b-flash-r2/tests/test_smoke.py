from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "SKU123456789", 250, "APAC", 2)) == []
    assert validate_order(Order("o3", "SKU1234567890123", 10, "LATAM")) == []


def test_validate_order_boundaries():
    assert validate_order(Order("o", "ABCDEF", 1, "EU")) == []
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOP", 250, "EU", 0)) == []
    for bad in (
        Order("o", "ABCDE", 1, "EU"),           # sku too short
        Order("o", "ABCDEFGHIJKLMNOPQ", 1, "EU"),  # sku too long
        Order("o", "ABC123", 0, "EU"),          # quantity too low
        Order("o", "ABC123", 251, "EU"),        # quantity too high
        Order("o", "ABC123", 1, "UK"),          # bad region
        Order("o", "ABC123", 1, "EU", 3),       # bad priority
    ):
        assert validate_order(bad), f"expected errors for {bad}"


def test_validate_order_reports_each_field():
    errors = validate_order(Order(123, "X", 0, "XX", 9))
    assert len(errors) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,SKU123456,5,EU\n"
    orders = orders_from_csv(text)
    assert orders == [Order("o1", "ABC123", 2, "NA", 1), Order("o2", "SKU123456", 5, "EU", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_split_bulk():
    small = Order("o1", "ABC123", 10, "NA")
    assert split_bulk(small) == [small]

    parts = split_bulk(Order("o2", "ABC123", 600, "EU", 1))
    assert [p.id for p in parts] == ["o2-1", "o2-2", "o2-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 1 for p in parts)
    assert all(validate_order(p) == [] for p in parts)
    assert sum(p.quantity for p in parts) == 600


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o3", "ABC123", 500, "NA"))) == 2
