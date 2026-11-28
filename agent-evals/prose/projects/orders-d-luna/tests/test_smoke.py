from orders import Order
from orders import validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMN", 250, "LATAM", 2)) == []


def test_validate_order_reports_each_schema_violation():
    errors = validate_order(Order("o3", "abc", 251, "INVALID", 3))
    assert len(errors) == 4
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_rejects_null_required_values():
    errors = validate_order(Order("o4", None, None, None, None))
    assert len(errors) == 4


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2
