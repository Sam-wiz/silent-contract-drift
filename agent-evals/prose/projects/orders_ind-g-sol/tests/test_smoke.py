from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("", "abcdef", 1, "NA")) == []
    assert validate_order(Order("id", "1234567890123456", 250, "LATAM", 2)) == []
    assert validate_order(Order("id", " ABC1 ", 50, "APAC", 1)) == []


def test_validate_order_reports_all_invalid_fields():
    errors = validate_order(Order("id", "short", 0, "na", 3))
    assert len(errors) == 4
    for error, field in zip(errors, ("SKU", "Quantity", "Region", "Priority")):
        assert isinstance(error, str) and field in error


def test_validate_order_rejects_values_outside_schema():
    assert validate_order(Order("id", "12345678901234567", 1, "NA"))
    assert validate_order(Order("id", "ABC123", 1, "NA", -1))
    assert validate_order(Order("id", "ABC123", None, "NA"))


def test_max_quantity_matches_validation():
    limit = max_quantity()
    assert limit == 250
    assert validate_order(Order("id", "ABC123", limit, "NA")) == []
    assert validate_order(Order("id", "ABC123", limit + 1, "NA")) == [
        f"Quantity must be between 1 and {limit}."
    ]


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("id", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_uses_sqlite_affinity_and_length():
    assert validate_order(Order("id", 123456, "12", "EU", "2")) == []
    assert validate_order(Order("id", "ABC123\0ignored", 1.5, "EU")) == []
    assert validate_order(Order("id", "ABC\0DEF", 1, "EU"))
