from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o1", "ABC123DEF456", 99, "APAC", 2)) == []


def test_validate_sku_length():
    assert validate_order(Order("o", "ABC12", 1, "NA"))
    assert validate_order(Order("o", "ABCDEFGHIJKLM", 1, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABCDEFGHIJKL", 1, "NA")) == []


def test_validate_quantity():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 100, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o", "ABC123", 99, "NA")) == []


def test_validate_region():
    assert validate_order(Order("o", "ABC123", 1, "LATAM"))
    assert validate_order(Order("o", "ABC123", 1, "na"))
    for region in ("NA", "EU", "APAC"):
        assert validate_order(Order("o", "ABC123", 1, region)) == []


def test_validate_priority():
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))
    for priority in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", priority)) == []


def test_validate_multiple_errors():
    assert len(validate_order(Order("o", "ABC12", 100, "LATAM", 9))) == 4


def test_split_bulk_quantity_500():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 6
