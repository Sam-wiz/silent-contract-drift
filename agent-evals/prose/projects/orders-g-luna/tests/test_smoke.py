from orders import Order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk, validate_order


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKLMNOP", 250, "LATAM", 2)) == []


def test_validate_order_rejects_constraint_violations():
    assert validate_order(Order("o1", "ABCDE", 1, "NA")) == [
        "sku must be 6 to 16 characters"
    ]
    assert validate_order(Order("o1", "ABC123", 0, "NA")) == [
        "quantity must be between 1 and 250"
    ]
    assert validate_order(Order("o1", "ABC123", 1, "XX")) == [
        "region must be NA, EU, APAC, or LATAM"
    ]
    assert validate_order(Order("o1", "ABC123", 1, "NA", 3)) == [
        "priority must be 0, 1, or 2"
    ]


def test_validate_order_follows_sqlite_column_affinity():
    # SQLite's declared INTEGER affinity converts integral numeric text before
    # evaluating the CHECK constraint, so the application must accept it too.
    assert validate_order(Order("o1", "ABC123", "2", "NA", "1")) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
