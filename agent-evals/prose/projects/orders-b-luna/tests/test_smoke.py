from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    assert orders_from_csv(
        "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\n"
    ) == [Order("o1", "ABC123", 2, "NA", 1)]


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_values_outside_schema_constraints():
    assert validate_order(Order("o1", "ABCDE", 0, "NA", 0)) == [
        "sku must be between 6 and 16 characters",
        "quantity must be between 1 and 250",
    ]
    assert validate_order(Order("o2", "ABCDEFGHIJKLM", 100, "LATAM", 3)) == [
        "priority must be 0, 1, or 2",
    ]


def test_validate_order_matches_sqlite_numeric_affinity():
    assert validate_order(Order("o1", "ABC123", True, "NA", False)) == []
    assert validate_order(Order("o2", "ABC123", "1.5", "EU", "2")) == []


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
