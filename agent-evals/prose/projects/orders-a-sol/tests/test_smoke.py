from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import REGIONS, max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_split_bulk_500_units():
    order = Order("bulk", "ABC123", 500, "NA")
    assert len(split_bulk(order)) == 2


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o", "ABC123", 1, "NA")) == []
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    assert validate_order(Order("o", "      ", 50, "APAC", 1)) == []


def test_validate_order_reports_each_invalid_field():
    errors = validate_order(Order("o", "ABCDE", 0, "eu", 3))
    assert len(errors) == 4
    for field, error in zip(("sku", "quantity", "region", "priority"), errors):
        assert error.startswith(f"Invalid {field}:")

    errors = validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", max_quantity() + 1, "EU", -1))
    assert len(errors) == 3


def test_validate_order_uses_warehouse_regions():
    assert REGIONS == ("NA", "EU", "APAC", "LATAM")
    for region in REGIONS:
        assert validate_order(Order("o", "ABC123", 1, region)) == []
    assert validate_order(Order("o", "ABC123", 1, "latam")) == [
        "Invalid region: expected one of NA, EU, APAC, LATAM"
    ]


def test_validate_order_matches_sqlite_value_semantics():
    assert validate_order(Order(None, "ABC123\x00ignored", "99", "EU", "2")) == []
    assert validate_order(Order("o", 123456, 1.5, "APAC", 0)) == []
    assert validate_order(Order("o", "ABC\x00123", 1, "NA"))
    assert validate_order(Order("o", "ABC123", 1, "NA", 1.5))
    assert len(validate_order(Order("o", None, None, None, None))) == 4
    assert validate_order(Order("o", "ABC123", 2**63, "NA"))
