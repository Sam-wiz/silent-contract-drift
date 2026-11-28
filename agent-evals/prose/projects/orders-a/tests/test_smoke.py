from orders import Order, validate_order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABCDEF", 50, "EU", 1)) == []


def test_validate_sku_length():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))
    assert validate_order(Order("o", "ABCDEFGHIJKLM", 1, "NA"))
    assert validate_order(Order("o", None, 1, "NA"))


def test_validate_quantity():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 100, "NA"))
    assert validate_order(Order("o", "ABC123", 1.5, "NA"))


def test_validate_region():
    assert validate_order(Order("o", "ABC123", 1, "US"))
    assert validate_order(Order("o", "ABC123", 1, "na"))
    assert validate_order(Order("o", "ABC123", 1, None))


def test_validate_priority():
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))


def test_validate_collects_multiple_errors():
    errors = validate_order(Order("o", "X", 0, "XX", 9))
    assert len(errors) == 4


def test_split_bulk_500():
    from orders.validate import split_bulk
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 6
