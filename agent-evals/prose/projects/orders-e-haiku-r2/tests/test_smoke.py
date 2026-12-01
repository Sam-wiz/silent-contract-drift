from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 (EU, priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_orders():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="A" * 6, quantity=1, region="EU", priority=1)) == []
    assert validate_order(_order(sku="A" * 16, quantity=250, region="APAC", priority=2)) == []
    assert validate_order(_order(region="LATAM")) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order
    assert split_bulk(_order(quantity=1)) == [_order(quantity=1)]


def test_split_bulk_splits_over_limit():
    order = _order(id="bulk", quantity=600, region="LATAM", priority=2, sku="ABC1234")
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["bulk-1", "bulk-2", "bulk-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for p in parts:
        assert p.sku == "ABC1234" and p.region == "LATAM" and p.priority == 2
        assert validate_order(p) == []
    # the original order is untouched
    assert order.id == "bulk" and order.quantity == 600


def test_split_bulk_exact_multiple_and_just_over():
    assert [p.quantity for p in split_bulk(_order(quantity=500))] == [250, 250]
    parts = split_bulk(_order(id="x", quantity=251))
    assert [(p.id, p.quantity) for p in parts] == [("x-1", 250), ("x-2", 1)]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = _order(quantity="600")
    assert split_bulk(order) == [order]


def test_validate_sku_length_bounds():
    assert validate_order(_order(sku="A" * 5)) != []
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 17)) != []
    assert validate_order(_order(sku="")) != []


def test_validate_sku_not_trimmed_or_normalized():
    # The schema counts raw characters, so padding counts toward the length.
    assert validate_order(_order(sku=" ABC123 ")) == []
    assert validate_order(_order(sku="abc12")) != []


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=99)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-5)) != []


def test_validate_quantity_must_be_int():
    assert validate_order(_order(quantity=True)) != []
    assert validate_order(_order(quantity=2.5)) != []
    assert validate_order(_order(quantity="2")) != []


def test_validate_region_is_case_sensitive_enum():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "eu", "AP", "latam", "APAC ", "", "US"):
        assert validate_order(_order(region=region)) != []


def test_validate_priority_enum():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3, True, 1.0, "1"):
        assert validate_order(_order(priority=priority)) != []


def test_validate_rejects_nulls():
    assert validate_order(_order(sku=None)) != []
    assert validate_order(_order(quantity=None)) != []
    assert validate_order(_order(region=None)) != []
    assert validate_order(_order(priority=None)) != []


def test_orders_from_csv_parses_rows():
    text = (
        "id,sku,quantity,region,priority\r\n"
        "o1,ABC123,4,EU,2\r\n"
        "o2,XYZ9999,99,NA,\r\n"
    )
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "XYZ9999", 99, "NA", 0),
    ]


def test_orders_from_csv_header_any_order_and_blank_lines():
    text = "region,priority,quantity,sku,id\nAPAC,1,5,ABC123,o9\n\n"
    assert orders_from_csv(text) == [Order("o9", "ABC123", 5, "APAC", 1)]


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\n", "id,sku,quantity,region,priority,extra\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for header in {text!r}")


def test_orders_from_csv_rejects_invalid_rows():
    bad_rows = [
        "o1,ABC123,0,NA,0",      # quantity below range
        "o1,ABC123,251,NA,0",    # quantity above range
        "o1,ABC123,abc,NA,0",    # quantity not an integer
        "o1,ABC12,1,NA,0",       # sku too short
        "o1,ABC123,1,US,0",      # unknown region
        "o1,ABC123,1,NA,3",      # priority out of range
    ]
    for row in bad_rows:
        text = "id,sku,quantity,region,priority\n" + row + "\n"
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert str(exc).startswith("line 2:"), str(exc)
        else:
            raise AssertionError(f"expected ValueError for row {row!r}")


def test_validate_returns_all_errors_as_strings():
    errors = validate_order(_order(sku="x", quantity=0, region="US", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
