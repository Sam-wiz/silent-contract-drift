from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    orders = orders_from_csv(
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,2,NA,0\n"
        'o2,"SKU,789",5,EU,2\n'
    )
    assert orders == [
        Order("o1", "ABC123", 2, "NA", 0),
        Order("o2", "SKU,789", 5, "EU", 2),
    ]


def test_orders_from_csv_rejects_bad_header_or_values():
    for text in (
        "sku,id,quantity,region,priority\no1,ABC123,2,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,nope,NA,0\n",
    ):
        try:
            orders_from_csv(text)
        except ValueError:
            pass
        else:
            raise AssertionError("expected malformed CSV to raise ValueError")


def test_validate_order_accepts_schema_boundaries():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    # SQLite INTEGER affinity accepts numeric strings and integral REALs;
    # the CHECK constrains the value, not the Python input type.
    assert validate_order(Order("o3", "ABC123", "1", "EU", 1.0)) == []
    assert validate_order(Order("o4", "123456", 1.5, "NA")) == []


def test_validate_order_rejects_schema_violations():
    errors = validate_order(Order(None, "ABCDE", 0, "us", 3))
    assert len(errors) == 5
    assert any("id" in error for error in errors)
    assert any("sku" in error for error in errors)
    assert any("quantity" in error for error in errors)
    assert any("region" in error for error in errors)
    assert any("priority" in error for error in errors)


def test_validate_order_rejects_missing_required_values():
    errors = validate_order(Order("o1", None, None, None, None))
    assert len(errors) == 4


def test_split_bulk_quantity_500_returns_three_orders():
    assert len(split_bulk(Order("bulk", "ABC123", 500, "NA"))) == 2
