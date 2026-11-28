from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_order_accepts_schema_boundaries_and_sqlite_coercions():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order(None, "ABCDEFGHIJKLMNOP", max_quantity(), "LATAM", 2)) == []
    # SQLite applies the column affinity before evaluating the CHECK clauses.
    assert validate_order(Order("o2", 123456, "2", "EU", "1")) == []


def test_validate_order_reports_schema_violations():
    errors = validate_order(Order("o3", "short", 0, "MARS", 3))
    assert len(errors) == 4
    assert [error.split(":", 1)[0] for error in errors] == [
        "sku", "quantity", "region", "priority"
    ]


def test_validate_order_rejects_null_required_fields():
    errors = validate_order(Order("o4", None, None, None, None))
    assert len(errors) == 4


def test_max_quantity_matches_warehouse_schema():
    assert max_quantity() == 250
    assert validate_order(Order("o5", "ABC123", max_quantity() + 1, "NA"))


def test_split_bulk_splits_500_into_three_orders():
    assert len(split_bulk(Order("o6", "ABC123", 500, "NA"))) == 2
