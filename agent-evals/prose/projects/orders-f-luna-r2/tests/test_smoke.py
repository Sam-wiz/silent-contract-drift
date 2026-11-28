from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "123456", 1, "NA", 0)) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []


def test_validate_order_reports_each_invalid_field():
    errors = validate_order(Order("o3", "short", 300, "UNKNOWN", 3))
    assert len(errors) == 4
    assert all(isinstance(error, str) and error for error in errors)
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_matches_sqlite_affinity_and_null_rules():
    # INTEGER affinity stores 1.0 as an integer and SQLite accepts 1.5 under
    # the schema's range CHECK; id has no explicit NOT NULL constraint.
    assert validate_order(Order(None, 123456, 1.5, "EU", 1)) == []


def test_validate_order_rejects_null_constrained_fields():
    assert len(validate_order(Order("o4", None, None, None, None))) == 4


def test_split_bulk_500_quantity_returns_two_orders():
    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2
