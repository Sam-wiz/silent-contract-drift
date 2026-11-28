from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders import validate_order
from orders.validate import max_quantity


def _o(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_o()) == []
    assert validate_order(Order("o2", "ABC123", 5, "EU")) == []  # default priority


def test_validate_sku_length_bounds():
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=""))
    assert validate_order(_o(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-1))
    assert validate_order(_o(quantity=None))
    assert validate_order(_o(quantity=2.5))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("MARS", "na", "", None):
        assert validate_order(_o(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (3, -1, None):
        assert validate_order(_o(priority=p))


def test_validate_reports_every_error():
    errors = validate_order(_o(sku="X", quantity=0, region="MARS", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) for e in errors)


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 3, "EU", 1)
    assert str(o) == "Order o1: 3 x ABC123 (EU, priority 1)"
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=3, region='EU', priority=1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,3,EU,1\no2,XYZ9999,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 3, "EU", 1),
        Order("o2", "XYZ9999", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv

    for bad in (
        "id,sku,quantity\no1,ABC123,3\n",
        "id,sku,quantity,region,priority\no1,ABC123,many,EU,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,3\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_validation():
    m = max_quantity()
    assert m == 250
    assert validate_order(Order("o", "ABC123", m, "NA")) == []
    assert validate_order(Order("o", "ABC123", m + 1, "NA"))


def test_split_bulk():
    from orders.validate import split_bulk

    small = Order("o1", "ABC123", 250, "NA")
    assert split_bulk(small) == [small]
    assert split_bulk(small)[0] is small

    parts = split_bulk(Order("o1", "ABC123", 600, "LATAM", 2))
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)

    exact = split_bulk(Order("o2", "ABC123", 500, "EU"))
    assert [p.quantity for p in exact] == [250, 250]

    # invalid quantities are left for validate_order to report
    for q in (0, -5, None, 2.5):
        o = Order("o3", "ABC123", q, "NA")
        assert split_bulk(o) == [o]


def test_split_bulk_500_returns_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(Order("o9", "ABC123", 500, "NA"))) == 2
