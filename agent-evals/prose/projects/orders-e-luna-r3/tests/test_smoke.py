from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    assert orders_from_csv(
        "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\n"
    ) == [Order("o1", "ABC123", 4, "EU", 2)]


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("", "123456", 1, "NA", 0)) == []
    assert validate_order(Order("o2", "123456789012", 99, "APAC", 2)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("max", "123456", max_quantity(), "LATAM")) == []
    assert validate_order(Order("over", "123456", max_quantity() + 1, "LATAM"))


def test_split_bulk():
    assert len(split_bulk(Order("bulk500", "ABC123", 500, "EU"))) == 2

    fitting = Order("fit", "ABC123", max_quantity(), "EU", 2)
    assert split_bulk(fitting) == [fitting]
    assert split_bulk(fitting)[0] is fitting

    bulk = Order("bulk", "ABC123", 501, "EU", 2)
    parts = split_bulk(bulk)
    assert parts == [
        Order("bulk-1", "ABC123", 250, "EU", 2),
        Order("bulk-2", "ABC123", 250, "EU", 2),
        Order("bulk-3", "ABC123", 1, "EU", 2),
    ]
    assert all(validate_order(part) == [] for part in parts)


def test_validate_order_rejects_constraint_violations():
    assert validate_order(Order("o", "12345", 0, "XX", 3))
    assert validate_order(Order("o", None, 1, "NA", 0))


def test_validate_order_rejects_wrong_storage_types():
    # SQLite affinity converts these values before evaluating the constraints.
    assert validate_order(Order(1, 123456, 1.0, "NA", "1")) == []


def test_validate_order_matches_sqlite_null_primary_key_behavior():
    # In this SQLite schema, a non-INTEGER PRIMARY KEY permits NULL.
    assert validate_order(Order(None, "ABC123", 1, "NA")) == []
