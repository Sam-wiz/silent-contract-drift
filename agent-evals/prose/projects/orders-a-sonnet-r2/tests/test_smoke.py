from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders.validate import validate_order


def _o(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_o()) == []
    assert validate_order(_o(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []
    assert validate_order(Order("o", "ABC123", 5, "EU")) == []


def test_validate_sku_bounds():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=None))
    assert validate_order(_o(sku="A" * 6)) == []


def test_validate_sku_not_normalized():
    # The DB counts raw characters: padding counts, nothing is stripped.
    assert validate_order(_o(sku="  ABC  ")) == []
    assert validate_order(_o(sku=" ABCD ")) == []
    assert validate_order(_o(sku="abc123")) == []


def test_validate_quantity_bounds():
    for bad in (0, 251, -1, None, 1.5, True, "5"):
        assert validate_order(_o(quantity=bad)), bad
    for good in (1, 99, 100, 250):
        assert validate_order(_o(quantity=good)) == []


def test_validate_region():
    for bad in ("na", "US", "", None, "NA "):
        assert validate_order(_o(region=bad)), bad
    for good in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=good)) == []


def test_validate_priority():
    for bad in (3, -1, None, 1.5, True, "1"):
        assert validate_order(_o(priority=bad)), bad
    for good in (0, 1, 2):
        assert validate_order(_o(priority=good)) == []


def test_validate_collects_all_errors():
    errs = validate_order(_o(sku="x", quantity=0, region="XX", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_repr_and_str():
    o = Order("o1", "ABC123", 3, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=3, region='EU', priority=1)"
    assert str(o) == "Order o1: 3 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,3,EU,1\no2,XYZ789,10,NA,\n\n"
    got = orders_from_csv(text)
    assert got == [Order("o1", "ABC123", 3, "EU", 1), Order("o2", "XYZ789", 10, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in ("id,sku\no1,A\n", "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,1,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            pass
        else:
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
    ok = _o(quantity=m)
    assert split_bulk(ok) == [ok] and split_bulk(ok)[0] is ok
    parts = split_bulk(_o(id="b", quantity=2 * m + 1, region="EU", priority=2))
    assert [p.id for p in parts] == ["b-1", "b-2", "b-3"]
    assert [p.quantity for p in parts] == [m, m, 1]
    assert all(p.region == "EU" and p.priority == 2 and p.sku == "ABC123" for p in parts)
    assert all(validate_order(p) == [] for p in parts)
    assert sum(p.quantity for p in parts) == 2 * m + 1
    big = _o(quantity=m + 1)
    split_bulk(big)
    assert big.quantity == m + 1 and big.id == "o1"
    bad = _o(quantity=None)
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
