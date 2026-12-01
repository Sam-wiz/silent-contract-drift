from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_orders():
    assert validate_order(_order()) == []
    # Boundary values allowed by db/schema.sql.
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_validate_rejects_sku_length():
    assert len(validate_order(_order(sku="A" * 5))) == 1
    assert len(validate_order(_order(sku="A" * 17))) == 1
    assert len(validate_order(_order(sku=""))) == 1


def test_validate_rejects_sku_non_string():
    assert len(validate_order(_order(sku=None))) == 1
    assert len(validate_order(_order(sku=123456))) == 1


def test_validate_rejects_quantity_out_of_range():
    assert len(validate_order(_order(quantity=0))) == 1
    assert len(validate_order(_order(quantity=251))) == 1
    assert max_quantity() == 250
    assert len(validate_order(_order(quantity=max_quantity() + 1))) == 1
    assert len(validate_order(_order(quantity=-1))) == 1


def test_validate_rejects_quantity_non_integer():
    assert len(validate_order(_order(quantity=None))) == 1
    assert len(validate_order(_order(quantity=2.0))) == 1
    assert len(validate_order(_order(quantity=True))) == 1


def test_validate_rejects_bad_region():
    assert len(validate_order(_order(region="na"))) == 1  # case-sensitive, like the CHECK
    assert len(validate_order(_order(region="US"))) == 1
    assert len(validate_order(_order(region=None))) == 1


def test_validate_rejects_bad_priority():
    assert len(validate_order(_order(priority=3))) == 1
    assert len(validate_order(_order(priority=-1))) == 1
    assert len(validate_order(_order(priority=None))) == 1
    assert len(validate_order(_order(priority=True))) == 1


def test_validate_rejects_bad_id():
    assert len(validate_order(_order(id=None))) == 1


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    pieces = split_bulk(order)
    assert pieces == [order]
    assert pieces[0] is order


def test_split_bulk_splits_oversized_order():
    limit = max_quantity()
    order = _order(id="big", quantity=limit * 2 + 7, sku="ABC123", region="LATAM", priority=2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in pieces] == [limit, limit, 7]
    assert sum(p.quantity for p in pieces) == order.quantity
    for p in pieces:
        assert p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2
        assert validate_order(p) == []


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(id="q500", quantity=500))) == 2


def test_split_bulk_exact_multiple():
    limit = max_quantity()
    pieces = split_bulk(_order(id="x", quantity=limit * 2))
    assert [p.quantity for p in pieces] == [limit, limit]


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="X", quantity=0, region="MARS", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
