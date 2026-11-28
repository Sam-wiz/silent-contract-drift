from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders import validate_order


def _o(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_o()) == []
    assert validate_order(_o(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []
    assert validate_order(Order("o2", "ABC123", 5, "EU")) == []  # default priority


def test_validate_sku_length_bounds():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-3))
    assert validate_order(_o(quantity="5"))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("na", "MARS", "", None):
        assert validate_order(_o(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (-1, 3, "1", None):
        assert validate_order(_o(priority=p))


def test_validate_reports_every_error():
    errs = validate_order(_o(sku="X", quantity=0, region="??", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_repr_and_str():
    o = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert eval(repr(o)) == o
    assert str(o) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,xyz 789,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "xyz 789", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    h = "id,sku,quantity,region,priority\n"
    for bad in ("id,sku,qty,region,priority\n", h + "o1,ABC123,x,EU,0\n",
                h + "o1,ABC123,1,EU,high\n", h + "o1,ABC123,1,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad!r}")
    # out-of-range values parse; validate_order is what rejects them
    (o,) = orders_from_csv(h + "o1,AB,500,MARS,7\n")
    assert len(validate_order(o)) == 4


def test_max_quantity():
    from orders.validate import max_quantity
    assert max_quantity() == 250
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    m = max_quantity()
    o = _o(quantity=m)
    assert split_bulk(o) == [o]
    assert split_bulk(o)[0] is o
    small = _o(quantity=3)
    assert split_bulk(small) == [small]

    parts = split_bulk(_o(quantity=m + 1))
    assert [p.id for p in parts] == ["o1-1", "o1-2"]
    assert [p.quantity for p in parts] == [m, 1]

    big = _o(quantity=m * 3 + 7, sku="ABCDEF", region="LATAM", priority=2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3", "o1-4"]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == ("ABCDEF", "LATAM", 2) for p in parts)
    assert big.quantity == m * 3 + 7 and big.id == "o1"  # input not mutated

    assert split_bulk(_o(quantity="9999")) == [_o(quantity="9999")]


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
