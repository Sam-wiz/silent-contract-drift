from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_500_returns_two_orders():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("a", "ABC123", 1, "NA")) == []
    assert validate_order(Order("b", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("c", " ABC  ", 50, "APAC", 1)) == []


def test_validate_order_reports_invalid_fields():
    errors = validate_order(Order("a", "short", 0, "na", 3))
    assert len(errors) == 4
    for field in ("SKU", "Quantity", "Region", "Priority"):
        assert any(error.startswith(field) for error in errors)

    assert validate_order(Order("b", "ABCDEFGHIJKLMNOPQ", 1, "NA"))
    assert validate_order(Order("c", "ABC123", max_quantity() + 1, "NA"))
    assert validate_order(Order("d", "ABC123", 1, "NA", None))


def test_validate_order_matches_sqlite_value_handling():
    assert validate_order(Order(None, "ABC123", "1", "NA", "2")) == []
    assert validate_order(Order("a", "ABC123", 1.5, "NA")) == []
    assert validate_order(Order("b", "ABC\x00DEF", 1, "NA"))
    assert validate_order(Order("c", "ABC123", 1, b"NA"))
