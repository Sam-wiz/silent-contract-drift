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
    assert validate_order(Order("c", "ABC123", "2", "EU", 1)) == []


def test_validate_order_rejects_schema_violations():
    for field, value in (
        ("sku", "ABCDE"),
        ("sku", "ABCDEFGHIJKLMNOPQ"),
        ("sku", None),
        ("quantity", 0),
        ("quantity", 251),
        ("region", "na"),
        ("priority", 3),
    ):
        order = Order("a", "ABC123", 1, "NA")
        setattr(order, field, value)
        errors = validate_order(order)
        assert isinstance(errors, list) and errors
        assert all(isinstance(error, str) and field in error for error in errors)


def test_max_quantity():
    assert max_quantity() == 250


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
