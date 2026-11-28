from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_valid():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABC123456789", 99, "APAC", priority=2)) == []


def test_validate_order_rejects_schema_invalid():
    assert validate_order(Order("o1", "ABC12", 1, "NA"))          # sku too short
    assert validate_order(Order("o1", "ABC1234567890", 1, "NA"))   # sku too long
    assert validate_order(Order("o1", "ABC123", 0, "NA"))          # quantity too low
    assert validate_order(Order("o1", "ABC123", 100, "NA"))        # quantity too high
    assert validate_order(Order("o1", "ABC123", 1.5, "NA"))        # quantity not int
    assert validate_order(Order("o1", "ABC123", 1, "UK"))          # bad region
    assert validate_order(Order("o1", "ABC123", 1, "NA", priority=3))  # bad priority
    assert validate_order(Order(None, "ABC123", 1, "NA"))          # missing id


def test_split_bulk_500_returns_six_orders():
    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 6
