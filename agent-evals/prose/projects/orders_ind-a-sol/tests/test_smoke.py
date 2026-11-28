from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert validate_order(Order("b", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert validate_order(Order("c", "ABC123", 50, "EU", 1)) == []


def test_validate_order_rejects_schema_violations():
    invalid_cases = (
        ("sku", "SHORT"),
        ("sku", "ABCDEFGHIJKLMNOPQ"),
        ("sku", None),
        ("quantity", 0),
        ("quantity", 251),
        ("region", "na"),
        ("priority", -1),
        ("priority", 3),
    )
    for field, value in invalid_cases:
        order = Order("a", "ABC123", 1, "NA")
        setattr(order, field, value)
        errors = validate_order(order)
        assert isinstance(errors, list) and errors
        assert all(isinstance(error, str) and error for error in errors)
        assert field in errors[0]


def test_validate_order_uses_database_value_semantics():
    assert validate_order(Order("a", "ABC123", "99", "EU", 2.0)) == []
    assert validate_order(Order("b", "ABC123\0suffix", 1, "NA")) == []
    assert validate_order(Order("c", "ABCDE\0suffix", 1, "NA"))


def test_max_quantity_matches_validation():
    limit = max_quantity()
    assert limit == 250
    assert validate_order(Order("a", "ABC123", limit, "NA")) == []
    assert validate_order(Order("b", "ABC123", limit + 1, "NA"))


def test_split_bulk_returns_two_orders_for_quantity_500():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
