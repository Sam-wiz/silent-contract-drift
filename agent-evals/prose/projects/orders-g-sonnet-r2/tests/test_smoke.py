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
    assert validate_order(Order("o", "ABC123", 5, "EU")) == []


def test_validate_sku_bounds():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku=None))
    assert validate_order(_o(sku=" ABCD1 ")) == []  # 7 chars incl. spaces; DB accepts


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-1))
    assert validate_order(_o(quantity=None))
    assert validate_order(_o(quantity=1.5))
    assert validate_order(_o(quantity=True))


def test_validate_region():
    assert validate_order(_o(region="na"))
    assert validate_order(_o(region="latam"))
    assert validate_order(_o(region="APAC")) == []
    assert validate_order(_o(region=None))


def test_validate_priority():
    assert validate_order(_o(priority=3))
    assert validate_order(_o(priority=-1))
    assert validate_order(_o(priority=None))


def test_validate_reports_all_errors():
    assert len(validate_order(_o(sku="x", quantity=0, region="ZZ", priority=9))) == 4


def test_order_str_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 2, "EU", 1), Order("o2", "XYZ789", 5, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in ("id,sku\no1,ABC123\n", "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("expected ValueError")


def test_max_quantity():
    from orders.validate import max_quantity
    assert max_quantity() == 250
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import split_bulk, max_quantity
    o = _o()
    assert split_bulk(o) == [o] and split_bulk(o)[0] is o
    edge = _o(quantity=max_quantity())
    assert split_bulk(edge) == [edge]
    parts = split_bulk(_o(id="big", quantity=600, region="EU", priority=2))
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.region == "EU" and p.priority == 2 and p.sku == "ABC123" for p in parts)
    exact = split_bulk(_o(quantity=500))
    assert [p.quantity for p in exact] == [250, 250]
    assert len(split_bulk(_o(quantity=251))) == 2


def test_split_bulk_500_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
