from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_database_values():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "123456789012", 99, "APAC", 2)) == []
    # SQLite's declared affinities convert these before applying CHECKs.
    assert validate_order(Order("o3", 123456, "1", "EU", "0")) == []


def test_validate_order_rejects_constraint_violations():
    errors = validate_order(Order("o1", "short", 0, "XX", 3))
    assert len(errors) == 4
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_matches_sqlite_type_and_null_rules():
    # TEXT affinity converts an integer SKU to text; NULL fails NOT NULL.
    assert validate_order(Order("o1", 123456, 1, "NA")) == []
    errors = validate_order(Order("o1", None, 1, "NA"))
    assert len(errors) == 1 and "sku" in errors[0]


def test_split_bulk_returns_expected_number_of_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
