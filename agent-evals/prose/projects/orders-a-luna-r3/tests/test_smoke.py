from orders import Order
from orders import validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_rejects_schema_violations():
    order = Order("o", "ABCDE", 100, "US", 3)
    errors = validate_order(order)
    assert len(errors) == 4
    assert all(isinstance(error, str) and error for error in errors)


def test_validate_order_reports_null_required_fields():
    order = Order("o", None, None, None, None)
    errors = validate_order(order)
    assert len(errors) == 4


def test_split_bulk_500_creates_six_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 6
