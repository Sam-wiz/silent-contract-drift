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
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-1))
    assert validate_order(_o(quantity=None))
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=250)) == []


def test_validate_region():
    assert validate_order(_o(region="na"))
    assert validate_order(_o(region="LATAM")) == []
    assert validate_order(_o(region="MEA"))
    assert validate_order(_o(region=None))


def test_validate_priority():
    assert validate_order(_o(priority=3))
    assert validate_order(_o(priority=-1))
    assert validate_order(_o(priority=None))


def test_validate_reports_every_error():
    assert len(validate_order(_o(sku="x", quantity=0, region="??", priority=9))) == 4


from orders.utils import orders_from_csv


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ789", 5, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    for bad in ("id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,two,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,2,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity():
    from orders.validate import max_quantity
    m = max_quantity()
    assert m == 250
    assert validate_order(_o(quantity=m)) == []
    assert validate_order(_o(quantity=m + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    m = max_quantity()
    small = _o(quantity=m)
    assert split_bulk(small) == [small]
    assert split_bulk(small)[0] is small

    big = _o(id="o9", quantity=2 * m + 5, priority=2, region="EU")
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [m, m, 5]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == (big.sku, "EU", 2) for p in parts)
    assert big.quantity == 2 * m + 5 and big.id == "o9"

    assert len(split_bulk(_o(quantity=m + 1))) == 2
    bad = _o(quantity=0)
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_o(quantity=500))) == 2
