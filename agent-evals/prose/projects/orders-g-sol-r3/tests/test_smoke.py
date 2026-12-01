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
    assert validate_order(Order("o3", " abc  ", 1, "APAC", 1)) == []


def test_validate_order_matches_sqlite_affinity_and_text_length():
    assert validate_order(Order("o1", "é" * 6, "12", "NA", "2")) == []
    assert validate_order(Order("o2", "ABC123", 1.5, "NA")) == []
    assert validate_order(Order("o3", "ABC123\x00trailing text", 1, "NA")) == []


def test_validate_order_reports_rejected_fields():
    order = Order("o1", "ABC123", 1, "NA")
    for field, invalid_values in {
        "sku": ("ABCDE", "ABCDEFGHIJKLMNOPQ", "ABCDE\x00F", None),
        "quantity": (0, 251, "many", None),
        "region": ("na", "ANZ", None),
        "priority": (-1, 3, 1.5, None),
    }.items():
        for value in invalid_values:
            errors = validate_order(replace(order, **{field: value}))
            assert isinstance(errors, list)
            assert any(field in error for error in errors), (field, value, errors)


def test_max_quantity_matches_warehouse_limit():
    assert max_quantity() == 250


def test_split_bulk_returns_two_orders_for_quantity_500():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2
