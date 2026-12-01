from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_matches_schema():
    from orders import validate_order

    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("", "123456789012", 99, "APAC", 2)) == []
    assert validate_order(Order(None, "ABCDE", 0, "na", 3)) == [
        "id is required",
        "sku length must be between 6 and 16",
        "quantity must be between 1 and 250",
        "region must be one of NA, EU, APAC, LATAM",
        "priority must be 0, 1, or 2",
    ]


def test_validate_order_rejects_non_integer_numeric_values():
    from orders import validate_order

    assert validate_order(Order("o1", "ABC123", 1.5, "NA")) == [
        "quantity must be an integer"
    ]
    assert validate_order(Order("o1", "ABC123", 1, "NA", 0.5)) == [
        "priority must be an integer"
    ]


def test_orders_from_csv():
    orders = orders_from_csv(
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,2,NA,0\n"
        "o2,ZXCVBN,5,EU,2\n"
    )
    assert orders == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o2", "ZXCVBN", 5, "EU", 2),
    ]


def test_orders_from_csv_requires_exact_header():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,2,NA\n")
    except ValueError:
        pass
    else:
        raise AssertionError("expected invalid header to raise ValueError")


def test_split_bulk_quantity_500_returns_two_orders():
    from orders.validate import split_bulk

    split_orders = split_bulk(Order("bulk", "ABC123", 500, "NA"))
    assert len(split_orders) == 2
