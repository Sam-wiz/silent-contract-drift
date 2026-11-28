from dataclasses import replace

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert validate_order(Order("o3", "ABC123", 50, "APAC", 1)) == []


def test_max_quantity():
    assert max_quantity() == 250


def test_split_bulk_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_rejects_constraint_violations():
    order = Order("o1", "ABC123", 1, "NA")
    for field, invalid_values in (
        ("sku", (None, "ABCDE", "ABCDEFGHIJKLMNOPQ")),
        ("quantity", (None, 0, 251)),
        ("region", (None, "EMEA", "na")),
        ("priority", (None, -1, 3)),
    ):
        for value in invalid_values:
            errors = validate_order(replace(order, **{field: value}))
            assert errors, (field, value)
            assert all(isinstance(error, str) and field in error for error in errors)


def test_validate_order_uses_sqlite_affinity_and_length():
    assert validate_order(Order("o1", "ABC123", "1", "NA", "2")) == []
    assert validate_order(Order("o2", "ABC\x00123", 1, "NA"))
