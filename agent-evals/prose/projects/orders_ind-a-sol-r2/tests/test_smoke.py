from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 1)) == []
    assert validate_order(Order("o3", "123456", 50, "APAC", 2)) == []


def test_validate_order_reports_each_invalid_field():
    errors = validate_order(Order("o1", "ABCDE", 0, "na", 3))
    assert len(errors) == 4
    for field in ("SKU", "Quantity", "Region", "Priority"):
        assert any(field in error for error in errors)


def test_validate_order_rejects_other_out_of_range_and_null_values():
    assert len(validate_order(Order("o1", "ABCDEFGHIJKLMNOPQ", 251, "EU", -1))) == 3
    assert len(validate_order(Order("o1", None, None, None, None))) == 4


def test_max_quantity_matches_validation_boundary():
    limit = max_quantity()
    assert limit == 250
    assert validate_order(Order("o1", "ABC123", limit, "NA")) == []
    assert len(validate_order(Order("o1", "ABC123", limit + 1, "NA"))) == 1


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("o1", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_follows_sqlite_affinity_and_length():
    assert validate_order(Order("", 123456, "1", "EU", "2")) == []
    assert validate_order(Order("o1", "ABC123", 1.5, "NA")) == []
    assert validate_order(Order("o1", "ABCDE\0XYZ", 1, "NA"))
    assert validate_order(Order("o1", " ABC1 ", 1, "EU")) == []
