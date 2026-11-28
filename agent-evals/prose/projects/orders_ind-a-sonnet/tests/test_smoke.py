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
    assert validate_order(Order("o", "A" * 16, 250, "LATAM", 2)) == []
    assert validate_order(Order("o", "ABC123", 50, "EU")) == []


def test_validate_sku_length():
    assert validate_order(_order(sku="ABCDE"))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))
    assert validate_order(_order(sku=None))
    assert validate_order(_order(sku="A" * 6)) == []


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=99)) == []


def test_validate_region():
    for bad in ("latam", "na", "", None):
        assert validate_order(_order(region=bad))
    for good in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=good)) == []


def test_validate_priority():
    for bad in (3, -1, None, True):
        assert validate_order(_order(priority=bad))
    for good in (0, 1, 2):
        assert validate_order(_order(priority=good)) == []


def test_validate_collects_all_errors():
    errs = validate_order(Order("o", "x", 0, "ZZ", 9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 3, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=3, region='EU', priority=1)"
    assert str(o) == "Order o1: 3 x ABC123 -> EU (priority 1)"
    assert eval(repr(o)) == o


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,3,EU,1\no2,XYZ9999,10,APAC,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 3, "EU", 1),
        Order("o2", "XYZ9999", 10, "APAC", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in (
        "id,sku,quantity,region\no1,ABC123,3,EU\n",
        "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,3,EU\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(bad)


def test_max_quantity_matches_validation():
    from orders.validate import max_quantity
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import split_bulk
    fits = _order(quantity=250)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits
    parts = split_bulk(_order(id="o9", quantity=251, region="LATAM", priority=2))
    assert [(p.id, p.quantity) for p in parts] == [("o9-1", 250), ("o9-2", 1)]
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)
    parts = split_bulk(_order(id="b", quantity=1000))
    assert [p.quantity for p in parts] == [250] * 4
    parts = split_bulk(_order(id="c", quantity=777))
    assert sum(p.quantity for p in parts) == 777
    assert [p.id for p in parts] == ["c-1", "c-2", "c-3", "c-4"]
    assert all(validate_order(p) == [] for p in parts)
    bad = _order(quantity="lots")
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_order(id="big", quantity=500))) == 2
