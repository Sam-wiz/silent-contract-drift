from orders import Order, validate_order
from orders.utils import normalize_sku, total_units


def _ok(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_ok()) == []
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []  # default priority


def test_validate_sku_length_bounds():
    assert validate_order(_ok(sku="A" * 5)) != []
    assert validate_order(_ok(sku="A" * 6)) == []
    assert validate_order(_ok(sku="A" * 16)) == []
    assert validate_order(_ok(sku="A" * 17)) != []
    assert validate_order(_ok(sku="")) != []
    assert validate_order(_ok(sku=None)) != []


def test_validate_quantity_bounds():
    for q in (0, -1, 251):
        assert validate_order(_ok(quantity=q)) != []
    for q in (1, 99, 100, 250):
        assert validate_order(_ok(quantity=q)) == []
    assert validate_order(_ok(quantity=None)) != []
    assert validate_order(_ok(quantity="5")) != []


def test_validator_constants_match_schema():
    import re
    from pathlib import Path
    from orders import validate as v
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()

    def between(col):
        m = re.search(col + r".*?BETWEEN\s+(\d+)\s+AND\s+(\d+)", schema)
        assert m is not None, col
        return int(m.group(1)), int(m.group(2))

    def in_list(col):
        m = re.search(col + r".*?\bIN\s*\(([^)]*)\)", schema)
        assert m is not None, col
        return tuple(x.strip().strip("'") for x in m.group(1).split(","))

    assert (v.MIN_SKU_LEN, v.MAX_SKU_LEN) == between(r"length\(sku\)")
    assert (v.MIN_QUANTITY, v.MAX_QUANTITY) == between(r"quantity\s+INTEGER")
    assert v.REGIONS == in_list(r"region\s+TEXT")
    assert v.PRIORITIES == tuple(int(x) for x in in_list(r"priority\s+INTEGER"))


def test_max_quantity_matches_schema():
    from orders.validate import max_quantity
    assert max_quantity() == 250
    assert validate_order(_ok(quantity=max_quantity())) == []
    assert validate_order(_ok(quantity=max_quantity() + 1)) != []


def test_split_bulk_fits_unchanged():
    from orders.validate import split_bulk
    for q in (1, 250):
        o = _ok(quantity=q)
        out = split_bulk(o)
        assert out == [o] and out[0] is o


def test_split_bulk_splits():
    from orders.validate import split_bulk
    o = _ok(id="o9", quantity=251, region="EU", priority=2)
    out = split_bulk(o)
    assert [(p.id, p.quantity) for p in out] == [("o9-1", 250), ("o9-2", 1)]
    assert all(p.sku == o.sku and p.region == "EU" and p.priority == 2 for p in out)
    assert all(validate_order(p) == [] for p in out)
    assert o.quantity == 251 and o.id == "o9"  # original untouched

    out = split_bulk(_ok(quantity=500))
    assert [p.quantity for p in out] == [250, 250]
    out = split_bulk(_ok(quantity=1234))
    assert [p.quantity for p in out] == [250, 250, 250, 250, 234]
    assert sum(p.quantity for p in out) == 1234
    assert len({p.id for p in out}) == len(out)
    assert all(validate_order(p) == [] for p in out)


def test_split_bulk_500_returns_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_ok(quantity=500))) == 2


def test_split_bulk_leaves_invalid_alone():
    from orders.validate import split_bulk
    for o in (_ok(quantity=0), _ok(quantity=-5), _ok(quantity=None),
              _ok(quantity="999"), _ok(quantity=True), _ok(id=None, quantity=999)):
        assert split_bulk(o) == [o]


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_ok(region=r)) == []
    for r in ("na", "latam", "MEA", "", None):
        assert validate_order(_ok(region=r)) != []


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_ok(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_ok(priority=p)) != []


def test_validate_reports_all_errors():
    errs = validate_order(_ok(sku="x", quantity=0, region="??", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 3, "EU", 2)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=3, region='EU', priority=2)"
    assert str(o) == "Order o1: 3 x ABC123 -> EU (priority 2)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,3,EU,2\no2,XYZ789,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 3, "EU", 2),
        Order("o2", "XYZ789", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    for bad in ("id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,x,NA,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,1,NA\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5
