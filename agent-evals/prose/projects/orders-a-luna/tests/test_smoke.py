from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    for order in (
        Order("o1", "ABC123", 1, "NA"),
        Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2),
    ):
        assert validate_order(order) == []


def test_validate_order_rejects_schema_violations():
    cases = (
        Order("o1", "ABCDE", 1, "NA"),
        Order("o2", "ABCDEFGHIJKLMNOPQ", 1, "NA"),
        Order("o3", "ABC123", 0, "NA"),
        Order("o4", "ABC123", 251, "NA"),
        Order("o5", "ABC123", 1, "LATAM2"),
        Order("o6", "ABC123", 1, "EU", 3),
    )
    for order in cases:
        assert validate_order(order)


def test_validate_order_matches_sqlite_affinity():
    # SQLite converts a numeric value to TEXT for the sku column and accepts
    # an integral numeric string in an INTEGER column.
    assert validate_order(Order("o1", 123456, "7", "EU")) == []


def test_split_bulk_500_units_returns_two_orders():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
