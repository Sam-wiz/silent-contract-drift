from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []
    assert max_quantity() == 250


def test_validate_order_rejects_check_violations():
    cases = [
        (Order("o", "ABCDE", 1, "NA"), "sku"),
        (Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"), "sku"),
        (Order("o", "ABC123", 0, "NA"), "quantity"),
        (Order("o", "ABC123", 251, "NA"), "quantity"),
        (Order("o", "ABC123", 1, "MEA"), "region"),
        (Order("o", "ABC123", 1, "NA", 3), "priority"),
    ]
    for order, field in cases:
        assert any(field in error for error in validate_order(order))


def test_validate_order_matches_sqlite_affinity_and_null_rules():
    # The schema's declared types and CHECK expressions let SQLite coerce
    # these values; TEXT PRIMARY KEY also permits NULL in this rowid table.
    assert validate_order(Order(None, 123456, 1.0, "NA", 0)) == []
    assert validate_order(Order("o", "ABC123", None, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA", None))


def test_split_bulk_preserves_fitting_order_and_splits_oversized_order():
    fitting = Order("o", "ABC123", 250, "EU", 1)
    assert split_bulk(fitting) == [fitting]
    assert split_bulk(fitting)[0] is fitting

    assert len(split_bulk(Order("bulk500", "ABC123", 500, "APAC", 2))) == 2

    parts = split_bulk(Order("bulk", "ABC123", 501, "APAC", 2))
    assert [(part.id, part.quantity) for part in parts] == [
        ("bulk-1", 250),
        ("bulk-2", 250),
        ("bulk-3", 1),
    ]
    assert all(validate_order(part) == [] for part in parts)
