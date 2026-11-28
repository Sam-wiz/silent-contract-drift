from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_boundaries():
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("b", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert validate_order(Order("c", "ab 123", 50, "APAC", 1)) == []
    assert validate_order(Order("d", "ABCDEFGHIJKLM", 100, "EU")) == []


def test_validate_order_rejects_invalid_fields():
    order = Order("a", "ABC123", 1, "NA")
    for field, values in (
        ("sku", ("ABCDE", "ABCDEFGHIJKLMNOPQ", "ABC\0DEF", None)),
        ("quantity", (0, 251, None)),
        ("region", ("na", "EMEA", None)),
        ("priority", (-1, 3, None)),
    ):
        for value in values:
            errors = validate_order(replace(order, **{field: value}))
            assert len(errors) == 1
            assert field in errors[0].lower()

    assert len(validate_order(Order("b", "", 0, "", 3))) == 4


def test_split_bulk_returns_two_orders_for_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
