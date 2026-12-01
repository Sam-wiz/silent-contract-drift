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
    assert validate_order(_o(sku="A" * 16, quantity=250, region="APAC", priority=2)) == []
    assert validate_order(_o(region="EU", priority=1)) == []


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
    assert validate_order(_o(quantity=True))
    assert validate_order(_o(quantity=None))


def test_validate_region():
    assert validate_order(_o(region="na"))
    assert validate_order(_o(region="LATAM")) == []
    assert validate_order(_o(region="MEA"))
    assert validate_order(_o(region=None))


def test_validate_priority():
    assert validate_order(_o(priority=3))
    assert validate_order(_o(priority=-1))
    assert validate_order(_o(priority=None))


def test_validate_reports_all_errors():
    assert len(validate_order(_o(sku="x", quantity=0, region="ZZ", priority=9))) == 4


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 2, "EU", 1), Order("o2", "XYZ789", 5, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in ("id,sku\no1,ABC123\n", "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,1,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError("expected ValueError")


def test_max_quantity():
    from orders.validate import max_quantity
    assert max_quantity() == 250
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import split_bulk, max_quantity
    fits = _o(quantity=max_quantity())
    assert split_bulk(fits) == [fits]
    big = _o(id="b", quantity=max_quantity() * 2 + 7, priority=2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["b-1", "b-2", "b-3"]
    assert [p.quantity for p in parts] == [max_quantity(), max_quantity(), 7]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.sku == big.sku and p.region == big.region and p.priority == 2 for p in parts)
    assert big.id == "b"
    exact = split_bulk(_o(quantity=max_quantity() * 2))
    assert [p.quantity for p in exact] == [max_quantity()] * 2
    bad = _o(quantity="500")
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
