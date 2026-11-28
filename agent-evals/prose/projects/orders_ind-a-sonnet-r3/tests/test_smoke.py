from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders import validate_order


def _order(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP", quantity=250, region="LATAM", priority=2)) == []


def test_validate_sku_length():
    assert validate_order(_order(sku="ABCDE"))
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ"))
    assert validate_order(_order(sku="ABCDEF")) == []
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP")) == []


def test_validate_quantity_range():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=True))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=r)) == []
    for r in ("na", "MEA", "", None):
        assert validate_order(_order(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_order(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_order(priority=p))


def test_validate_reports_all_errors():
    errs = validate_order(_order(sku="A", quantity=0, region="X", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_repr_and_str():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\n\no2,XYZ9876,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ9876", 5, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    for bad in ("", "id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,1,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity():
    from orders.validate import max_quantity
    n = max_quantity()
    assert n == 250
    assert validate_order(_order(quantity=n)) == []
    assert validate_order(_order(quantity=n + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    n = max_quantity()
    fits = _order(quantity=n)
    assert split_bulk(fits) == [fits]
    big = _order(id="o9", quantity=2 * n + 7, region="LATAM", priority=1)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [n, n, 7]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.sku == big.sku and p.region == "LATAM" and p.priority == 1 for p in parts)
    assert [p.quantity for p in split_bulk(_order(quantity=2 * n))] == [n, n]
    assert big.id == "o9" and big.quantity == 2 * n + 7


def test_split_bulk_500_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_order(quantity=500))) == 2
