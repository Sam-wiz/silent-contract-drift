from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_values():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("o3", "ABC123", 50, "APAC", 1)) == []
    # SQLite applies numeric affinity before evaluating these CHECK constraints.
    assert validate_order(Order(None, "ABC123", "2.5", "NA", "2")) == []


def test_validate_order_reports_all_invalid_fields():
    assert validate_order(Order("o1", "short", 0, "na", 3)) == [
        "SKU must be between 6 and 16 characters long.",
        "Quantity must be between 1 and 250.",
        "Region must be NA, EU, APAC, or LATAM.",
        "Priority must be 0, 1, or 2.",
    ]
    assert len(validate_order(Order("o2", "ABCDEFGHIJKLMNOPQ", max_quantity() + 1, "EU"))) == 2
    assert len(validate_order(Order("o3", None, None, None, None))) == 4
    # SQLite text length stops at the first NUL.
    assert len(validate_order(Order("o4", "ABCDE\0FG", 1, "NA"))) == 1


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
