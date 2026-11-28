from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 4, "EU", 2)]


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMN", 250, "LATAM", 2)) == []


def test_validate_order_rejects_schema_violations():
    invalid_orders = [
        Order("o1", "ABCDE", 1, "NA"),
        Order("o2", "ABCDEFGHIJKLMNOPQ", 1, "NA"),
        Order("o3", "ABC123", 0, "NA"),
        Order("o4", "ABC123", 251, "NA"),
        Order("o5", "ABC123", 1, "APJ"),
        Order("o6", "ABC123", 1, "NA", 3),
        Order("o7", None, 1, "NA"),
        Order("o8", "ABC123", None, "NA"),
        Order("o9", "ABC123", 1, None),
        Order("o10", "ABC123", 1, "NA", None),
    ]
    for order in invalid_orders:
        assert validate_order(order), order


def test_validate_order_matches_sqlite_type_affinity():
    # SQLite's declared affinities coerce these values before checking them.
    assert validate_order(Order(7, 123456, "2", "EU", "1")) == []


def test_split_bulk_count():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
