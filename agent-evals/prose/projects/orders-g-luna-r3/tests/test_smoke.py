from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_valid_order():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "abcdefghijkl", 99, "APAC", 2)) == []


def test_validate_order_rejects_schema_violations():
    assert validate_order(Order("o1", "ABCDE", 1, "NA"))
    assert validate_order(Order("o1", "ABCDEFGHIJKLMNOPQ", 1, "NA"))
    assert validate_order(Order("o1", "ABC123", 0, "NA"))
    assert validate_order(Order("o1", "ABC123", 251, "NA"))
    assert validate_order(Order("o1", "ABC123", 1, "MARS"))
    assert validate_order(Order("o1", "ABC123", 1, "NA", 3))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o1", "ABC123", max_quantity(), "LATAM")) == []


def test_split_bulk():
    fitting = Order("o1", "ABC123", 250, "NA", 1)
    assert split_bulk(fitting) == [fitting]
    assert split_bulk(fitting)[0] is fitting

    assert len(split_bulk(Order("bulk500", "ABC123", 500, "EU"))) == 2

    split = split_bulk(Order("bulk", "ABC123", 501, "EU", 2))
    assert [(o.id, o.quantity) for o in split] == [
        ("bulk-1", 250),
        ("bulk-2", 250),
        ("bulk-3", 1),
    ]
    assert all(o.sku == "ABC123" and o.region == "EU" and o.priority == 2 for o in split)
    assert all(validate_order(order) == [] for order in split)


def test_validate_order_matches_sqlite_affinity_and_null_rules():
    # SQLite applies column affinity before evaluating the schema constraints.
    assert validate_order(Order(10, 123456, "2", "NA", "1")) == []
    assert validate_order(Order(None, "ABC123", 1, "NA")) == []
