from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABC1234567", 250, "LATAM", 2)) == []
    assert validate_order(Order("o3", "A" * 16, 99, "APAC")) == []


def test_max_quantity():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_validate_order_rejects_bad_fields():
    assert validate_order(Order(None, "ABC123", 1, "NA"))
    assert validate_order(Order("o", "ABC12", 1, "NA"))   # sku too short
    assert validate_order(Order("o", "A" * 17, 1, "NA"))  # sku too long
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", "5", "NA"))  # text fails DB BETWEEN
    assert validate_order(Order("o", "ABC123", 1, "US"))
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))


def test_validate_order_collects_all_errors():
    errors = validate_order(Order(None, "x", 0, "XX", 9))
    assert len(errors) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,DEF456,3,EU,\n"
    orders = orders_from_csv(text)
    assert orders == [
        Order("o1", "ABC123", 2, "NA", 1),
        Order("o2", "DEF456", 3, "EU", 0),
    ]


def test_split_bulk():
    fits = Order("o1", "ABC123", 10, "NA", 1)
    assert split_bulk(fits) == [fits]

    bulk = Order("o2", "ABC123", 501, "EU", 2)
    parts = split_bulk(bulk)
    assert [o.id for o in parts] == ["o2-1", "o2-2", "o2-3"]
    assert [o.quantity for o in parts] == [250, 250, 1]
    assert all(validate_order(o) == [] for o in parts)
    assert all(o.sku == "ABC123" and o.region == "EU" and o.priority == 2 for o in parts)
    assert total_units(parts) == 501


def test_split_bulk_exact_count():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2
