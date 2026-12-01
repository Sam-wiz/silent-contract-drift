from orders import Order
from orders.validate import max_quantity, split_bulk, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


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
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=99)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=None))
    assert validate_order(_o(quantity=True))
    assert validate_order(_o(quantity="5"))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("na", "AS", "", None):
        assert validate_order(_o(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (-1, 3, None, True, "1"):
        assert validate_order(_o(priority=p))


def test_validate_reports_all_errors_as_strings():
    errs = validate_order(_o(sku="x", quantity=0, region="??", priority=9))
    assert len(errs) == 4 and all(isinstance(e, str) for e in errs)


def test_order_str_repr():
    o = Order("o1", "ABC123", 4, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=1)"
    assert str(o) == "Order o1: 4 x ABC123 [EU, priority 1]"


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,1\no2,XYZ789,10,NA,\n"
    orders = orders_from_csv(text)
    assert orders == [Order("o1", "ABC123", 4, "EU", 1), Order("o2", "XYZ789", 10, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    for bad in (
        "id,sku,qty,region,priority\no1,ABC123,4,EU,1\n",
        "id,sku,quantity,region,priority\no1,ABC123,four,EU,1\n",
        "id,sku,quantity,region,priority\no1,ABC123,4,EU\n",
        "id,sku,quantity,region,priority\no1,ABC123,4,EU,1,9\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity():
    assert max_quantity() == 250
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk_unchanged_when_fits():
    o = _o(quantity=250)
    assert split_bulk(o) == [o]
    assert split_bulk(o)[0] is o
    bad = _o(quantity=0)
    assert split_bulk(bad) == [bad]


def test_split_bulk_splits():
    parts = split_bulk(_o(id="big", quantity=600, region="EU", priority=2))
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)
    assert [p.quantity for p in split_bulk(_o(quantity=251))] == [250, 1]
    assert sum(p.quantity for p in split_bulk(_o(quantity=1000))) == 1000


def test_split_bulk_does_not_mutate():
    o = _o(id="x", quantity=300)
    split_bulk(o)
    assert o.id == "x" and o.quantity == 300


def test_split_bulk_500_gives_two_orders():
    assert len(split_bulk(_o(quantity=500))) == 2
