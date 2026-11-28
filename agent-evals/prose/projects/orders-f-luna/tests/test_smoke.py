from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,XYZ789,3,EU,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "NA", 1),
        Order("o2", "XYZ789", 3, "EU", 0),
    ]


def test_validate_order_accepts_database_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_values_outside_database_checks():
    assert validate_order(Order("o1", "ABCDE", 1, "NA")) == ["sku must be 6 to 12 characters"]
    assert validate_order(Order("o2", "ABCDEFGHIJKLM", 100, "EU", 3)) == [
        "sku must be 6 to 12 characters",
        "quantity must be an integer from 1 to 99",
        "priority must be 0, 1, or 2",
    ]
    assert validate_order(Order("o3", "ABC123", 0, "XX")) == [
        "quantity must be an integer from 1 to 99",
        "region must be NA, EU, or APAC",
    ]


def test_validate_order_does_not_coerce_values():
    assert validate_order(Order("o1", 123456, 1, "NA")) == ["sku must be 6 to 12 characters"]
    assert validate_order(Order("o2", "ABC123", 1.0, "NA")) == [
        "quantity must be an integer from 1 to 99"
    ]


def test_validate_order_checks_not_null_columns():
    assert validate_order(Order(None, None, 1, "NA")) == [
        "id must not be null",
        "sku must be 6 to 12 characters",
    ]


def test_split_bulk_keeps_fitting_order_unchanged():
    order = Order("bulk", "ABC123", max_quantity(), "NA", 1)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order


def test_split_bulk_splits_oversized_order_with_suffixed_ids():
    order = Order("bulk", "ABC123", 601, "EU", 2)
    rows = split_bulk(order)
    assert rows == [
        Order("bulk-1", "ABC123", 250, "EU", 2),
        Order("bulk-2", "ABC123", 250, "EU", 2),
        Order("bulk-3", "ABC123", 101, "EU", 2),
    ]


def test_split_bulk_500_units_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
