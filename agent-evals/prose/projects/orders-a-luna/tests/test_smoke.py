from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o", "ABCDEF", 1, "NA", 0)) == []
    assert validate_order(Order("o", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_reports_each_schema_violation():
    errors = validate_order(Order("o", "short", 100, "LATAM", 3))
    assert len(errors) == 4
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_requires_not_null_fields():
    errors = validate_order(Order("o", None, None, None, None))
    assert len(errors) == 4


def test_split_bulk_500_units_returns_six_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 6
