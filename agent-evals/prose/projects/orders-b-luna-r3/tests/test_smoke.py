from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_reports_each_invalid_field():
    errors = validate_order(Order("o3", "ABCDE", 251, "EMEA", 3))
    assert errors == [
        "sku must be between 6 and 16 characters",
        "quantity must be between 1 and 250",
        "region must be one of NA, EU, APAC, LATAM",
        "priority must be 0, 1, or 2",
    ]


def test_validate_order_handles_required_values():
    assert validate_order(Order("o4", None, None, None, None)) == [
        "sku is required",
        "quantity is required",
        "region is required",
        "priority is required",
    ]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2
