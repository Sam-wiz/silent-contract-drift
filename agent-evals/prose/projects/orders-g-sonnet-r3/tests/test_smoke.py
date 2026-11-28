from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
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
    assert validate_order(_o(sku="A" * 16, quantity=250, region="APAC", priority=2)) == []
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
    assert validate_order(_o(quantity=None))
    assert validate_order(_o(quantity=1.5))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("na", "latam", "MEA", "", None):
        assert validate_order(_o(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (-1, 3, None, "1"):
        assert validate_order(_o(priority=p))


def test_validate_reports_all_errors_as_strings():
    errs = validate_order(_o(sku="x", quantity=0, region="??", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) and e for e in errs)


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n"
    a, b = orders_from_csv(text)
    assert a == Order("o1", "ABC123", 2, "EU", 1)
    assert b == Order("o2", "XYZ789", 5, "NA", 0)
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    for bad in ("id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,two,EU,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,2\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_validator():
    m = max_quantity()
    assert m == 250
    assert validate_order(_o(quantity=m)) == []
    assert validate_order(_o(quantity=m + 1))


def test_split_bulk_unchanged_when_fits():
    o = _o(quantity=250)
    assert split_bulk(o) == [o]
    assert split_bulk(o)[0] is o
    assert split_bulk(_o(quantity=1))[0].id == "o1"


def test_split_bulk_splits_over_limit():
    parts = split_bulk(_o(quantity=251, priority=2, region="EU"))
    assert [p.id for p in parts] == ["o1-1", "o1-2"]
    assert [p.quantity for p in parts] == [250, 1]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_many_parts_sum_and_valid():
    for qty in (500, 501, 1000, 1234):
        o = _o(quantity=qty)
        parts = split_bulk(o)
        assert sum(p.quantity for p in parts) == qty
        assert all(validate_order(p) == [] for p in parts)
        assert len({p.id for p in parts}) == len(parts)
        assert o.quantity == qty and o.id == "o1"  # input untouched
    assert [p.id for p in split_bulk(_o(quantity=500))] == ["o1-1", "o1-2"]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(_o(quantity=500))) == 2
