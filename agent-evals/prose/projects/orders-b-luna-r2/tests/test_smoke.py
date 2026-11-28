from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_string_representations():
    order = Order("o1", "ABC123", 2, "EU", 1)
    assert str(order) == "Order o1: 2 × ABC123 (EU)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    parsed = orders_from_csv(
        "id,sku,quantity,region,priority\n"
        'o1,ABC123,2,NA,0\n'
        '"o,2",XYZ789,3,EU,1\n'
    )
    assert parsed == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o,2", "XYZ789", 3, "EU", 1),
    ]


def test_validate_order_accepts_schema_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    # SQLite's column affinity accepts values it can coerce before CHECKs.
    assert validate_order(Order("o3", 123456, "2", "EU", 1.0)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250


def test_split_bulk_preserves_fitting_order():
    order = Order("bulk", "ABC123", 250, "EU", 2)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order


def test_split_bulk_creates_database_sized_orders():
    order = Order("bulk", "ABC123", 501, "EU", 2)
    parts = split_bulk(order)
    assert parts == [
        Order("bulk-1", "ABC123", 250, "EU", 2),
        Order("bulk-2", "ABC123", 250, "EU", 2),
        Order("bulk-3", "ABC123", 1, "EU", 2),
    ]
    assert all(validate_order(part) == [] for part in parts)


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "EU"))) == 2


def test_validate_order_reports_schema_violations():
    cases = [
        (Order("o1", "SHORT", 1, "NA"), "sku"),
        (Order("o1", "ABCDEFGHIJKLMNOPQ", 1, "NA"), "sku"),
        (Order("o1", "ABC123", 0, "NA"), "quantity"),
        (Order("o1", "ABC123", 251, "NA"), "quantity"),
        (Order("o1", "ABC123", 1, "UNKNOWN"), "region"),
        (Order("o1", "ABC123", 1, "NA", 3), "priority"),
        (Order("o1", None, 1, "NA"), "sku"),
    ]
    for order, field in cases:
        errors = validate_order(order)
        assert errors and isinstance(errors[0], str)
        assert field in errors[0]
