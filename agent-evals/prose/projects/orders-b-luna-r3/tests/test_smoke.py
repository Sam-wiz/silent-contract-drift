from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_validate_order_accepts_schema_boundaries():
    for order in (
        Order("o1", "ABC123", 1, "NA", 0),
        Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2),
    ):
        assert validate_order(order) == []


def test_validate_order_rejects_values_outside_schema():
    order = Order("o1", "ABCDE", 100, "US", 3)
    errors = validate_order(order)
    assert len(errors) == 4
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_rejects_missing_required_values():
    order = Order("o1", None, None, None, None)
    errors = validate_order(order)
    assert len(errors) == 4


def test_split_bulk_returns_expected_number_of_orders():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5
