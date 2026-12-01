from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    for sku in ("ABC123", "ABCDEFGHIJKLMN"):
        for quantity in (1, 250):
            for region in ("NA", "EU", "APAC", "LATAM"):
                for priority in (0, 1, 2):
                    assert validate_order(Order("o", sku, quantity, region, priority)) == []


def test_validate_order_rejects_schema_violations():
    cases = (
        (Order("o", "ABCDE", 1, "NA"), "sku"),
        (Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"), "sku"),
        (Order("o", "ABC123", 0, "NA"), "quantity"),
        (Order("o", "ABC123", 251, "NA"), "quantity"),
        (Order("o", "ABC123", 1, "LATAMX"), "region"),
        (Order("o", "ABC123", 1, "NA", 3), "priority"),
    )
    for order, field in cases:
        errors = validate_order(order)
        assert errors
        assert any(field in error for error in errors)


def test_validate_order_reports_multiple_errors():
    errors = validate_order(Order("o", "x", 0, "LATAMX", 9))
    assert len(errors) == 4


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
