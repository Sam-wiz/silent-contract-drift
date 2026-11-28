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
    assert validate_order(_order(sku="A" * 16, quantity=250, region="APAC", priority=2)) == []
    assert validate_order(_order(region="EU", priority=1)) == []


def test_validate_sku_length_bounds():
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))
    assert validate_order(_order(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(quantity=True))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=r)) == []
    for r in ("na", "latam", "MARS", "", None):
        assert validate_order(_order(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_order(priority=p)) == []
    for p in (3, -1, None):
        assert validate_order(_order(priority=p))


def test_validate_reports_every_error():
    errs = validate_order(_order(sku="X", quantity=0, region="??", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 [EU, priority 1]"
    assert eval(repr(o)) == o


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\n\no2,XYZ9999,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ9999", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    # parsing does not validate; validate_order does
    (o,) = orders_from_csv("id,sku,quantity,region,priority\no3,A,500,MARS,7\n")
    assert len(validate_order(o)) == 4


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    h = "id,sku,quantity,region,priority\n"
    for bad in ("", "id,sku\n", h + "o1,ABC123,x,NA,0\n", h + "o1,ABC123,1,NA\n", h + "o1,ABC123,1,NA,z\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity():
    from orders.validate import max_quantity
    q = max_quantity()
    assert validate_order(_order(quantity=q)) == []
    assert validate_order(_order(quantity=q + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    q = max_quantity()
    small = _order(quantity=q)
    assert split_bulk(small) == [small]
    assert split_bulk(small)[0] is small
    big = _order(id="o9", quantity=2 * q + 7, region="LATAM", priority=2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [q, q, 7]
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == (big.sku, "LATAM", 2) for p in parts)
    assert big.quantity == 2 * q + 7 and big.id == "o9"  # input untouched
    exact = split_bulk(_order(id="e", quantity=q + 1))
    assert [p.quantity for p in exact] == [q, 1]
    bad = _order(quantity="lots")
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_piece_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_order(id="b", quantity=500))) == 2
