from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, total_units


def _ok(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return validate_order(Order(**base))


def test_validate_valid():
    assert _ok() == []
    assert _ok(sku="A" * 16, quantity=250, region="APAC", priority=2) == []
    assert _ok(region="LATAM") == []
    assert _ok(region="EU", priority=1) == []


def test_validate_sku_bounds():
    assert _ok(sku="A" * 5)
    assert _ok(sku="A" * 17)
    assert _ok(sku="")
    assert _ok(sku="A" * 6) == []
    assert _ok(sku="A" * 12) == []
    assert _ok(sku="A" * 16) == []
    assert _ok(sku=None)
    # no normalization: padding counts toward length, like the database
    assert _ok(sku=" ABC12 ") == []


def test_validate_quantity_bounds():
    assert _ok(quantity=0)
    assert _ok(quantity=251)
    assert _ok(quantity=100) == []
    assert _ok(quantity=-1)
    assert _ok(quantity=1) == []
    assert _ok(quantity=99) == []
    assert _ok(quantity=250) == []
    assert _ok(quantity=None)
    assert _ok(quantity=True)


def test_max_quantity():
    assert max_quantity() == 250
    assert _ok(quantity=max_quantity()) == []
    assert _ok(quantity=max_quantity() + 1)


def test_split_bulk():
    fits = Order("o1", "ABC123", 250, "EU", 1)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    parts = split_bulk(Order("o1", "ABC123", 600, "EU", 1))
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 1 for p in parts)
    assert all(validate_order(p) == [] for p in parts)

    parts = split_bulk(Order("o2", "ABC123", 251, "NA"))
    assert [p.quantity for p in parts] == [250, 1]
    assert all(validate_order(p) == [] for p in parts)
    assert len(split_bulk(Order("o3", "ABC123", 500, "NA"))) == 2

    bad = Order("o4", "ABC123", "lots", "NA")
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_count():
    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2


def test_validate_region():
    assert _ok(region="na")
    assert _ok(region="LATAM") == []
    assert _ok(region="latam")
    assert _ok(region="MEA")
    assert _ok(region="")
    assert _ok(region=None)


def test_validate_priority():
    assert _ok(priority=3)
    assert _ok(priority=-1)
    assert _ok(priority=None)


def test_validate_reports_all_errors():
    assert len(_ok(sku="x", quantity=0, region="zz", priority=9)) == 4


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert str(o) == "Order o1: 2 x ABC123 [EU, priority 1]"
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ789", 5, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in (
        "id,sku,quantity\no1,ABC123,2\n",
        "id,sku,quantity,region,priority\no1,ABC123,two,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,2,NA\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {bad!r}")


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5
