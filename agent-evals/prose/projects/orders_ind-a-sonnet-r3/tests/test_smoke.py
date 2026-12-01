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


def test_validate_accepts_valid_and_boundaries():
    assert validate_order(_o()) == []
    assert validate_order(_o(sku="A" * 6, quantity=1, region="EU", priority=1)) == []
    assert validate_order(_o(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []


def test_validate_sku_length():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=""))
    assert validate_order(_o(sku=None))
    # the database does not strip whitespace, so neither do we
    assert validate_order(_o(sku="  AB  ")) == []


def test_validate_quantity():
    for bad in (0, 251, -1, None, True, 1.5, "5"):
        assert validate_order(_o(quantity=bad)), bad


def test_validate_region_is_exact():
    for bad in ("na", "latam", "MEA", "", None, "NA "):
        assert validate_order(_o(region=bad)), bad


def test_validate_priority():
    for bad in (3, -1, None, True, "1"):
        assert validate_order(_o(priority=bad)), bad


def test_validate_reports_every_problem():
    assert len(validate_order(_o(sku="x", quantity=0, region="zz", priority=9))) == 4


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 [EU, priority 1]"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ9999,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ9999", 5, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    for bad in ("id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,two,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,2,EU\n",
                "id,sku,quantity,region,priority\no1,ABC123,2,EU,0,9\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_max_quantity_matches_validation():
    from orders.validate import max_quantity
    m = max_quantity()
    assert m == 250
    assert validate_order(_o(quantity=m)) == []
    assert validate_order(_o(quantity=m + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    m = max_quantity()
    fits = _o(quantity=m)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    parts = split_bulk(_o(id="big", quantity=m * 2 + 5, region="EU", priority=2))
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [m, m, 5]
    assert all(p.region == "EU" and p.priority == 2 and p.sku == "ABC123" for p in parts)
    assert all(validate_order(p) == [] for p in parts)

    assert [p.quantity for p in split_bulk(_o(quantity=m + 1))] == [m, 1]
    assert len(split_bulk(_o(quantity=m * 2))) == 2
    bad = _o(quantity=None)
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
