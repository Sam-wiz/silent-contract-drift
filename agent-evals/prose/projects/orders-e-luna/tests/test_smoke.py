from orders import Order, validate_order
from orders.validate import REGIONS, max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_string_representations():
    order = Order("o1", "ABC123", 2, "EU")
    assert str(order) == "Order o1: ABC123 x 2 (EU, priority 0)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=0)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,0\no2,XYZ789,4,EU,2\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o2", "XYZ789", 4, "EU", 2),
    ]


def test_orders_from_csv_requires_header():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,2,NA\n")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid CSV header should be rejected")


def test_validate_order_accepts_schema_boundaries_and_default():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert max_quantity() == 250
    assert REGIONS == ("NA", "EU", "APAC", "LATAM")


def test_split_bulk_keeps_fitting_order_unchanged():
    order = Order("o1", "ABC123", 250, "NA", 1)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order


def test_split_bulk_splits_oversized_order():
    order = Order("bulk", "ABC123", 501, "EU", 2)
    parts = split_bulk(order)
    assert parts == [
        Order("bulk-1", "ABC123", 250, "EU", 2),
        Order("bulk-2", "ABC123", 250, "EU", 2),
        Order("bulk-3", "ABC123", 1, "EU", 2),
    ]
    assert all(validate_order(part) == [] for part in parts)


def test_split_bulk_500_units_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "EU"))) == 2


def test_validate_order_rejects_each_schema_constraint():
    assert validate_order(Order("o", "ABCDE", 1, "NA")) == ["sku length must be between 6 and 16"]
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA")) == ["sku length must be between 6 and 16"]
    assert validate_order(Order("o", "ABC123", 0, "NA")) == ["quantity must be between 1 and 250"]
    assert validate_order(Order("o", "ABC123", 251, "NA")) == ["quantity must be between 1 and 250"]
    assert validate_order(Order("o", "ABC123", 1, "UNKNOWN")) == ["region must be NA, EU, APAC, or LATAM"]
    assert validate_order(Order("o", "ABC123", 1, "NA", 3)) == ["priority must be 0, 1, or 2"]


def test_validate_order_handles_nulls_and_sqlite_integer_affinity():
    assert len(validate_order(Order("o", None, None, None, None))) == 4
    # SQLite INTEGER affinity stores integral numeric values as integers.
    assert validate_order(Order("o", "ABC123", 1.0, "EU", "2")) == []
    assert validate_order(Order("o", "ABC123", 1.5, "EU")) == ["quantity must be an integer between 1 and 250"]
