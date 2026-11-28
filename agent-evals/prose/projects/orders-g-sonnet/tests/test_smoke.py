from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import REGIONS, max_quantity, split_bulk, validate_order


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
    assert validate_order(_o(region="EU", priority=1)) == []
    assert validate_order(_o(region="LATAM")) == []


def test_validate_sku_length_bounds():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=""))


def test_validate_quantity_bounds():
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=99)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-1))


def test_validate_region():
    for bad in ("SA", "latam", "na", "", None):
        assert validate_order(_o(region=bad))


def test_validate_priority():
    assert validate_order(_o(priority=3))
    assert validate_order(_o(priority=-1))


def test_validate_types_and_multiple_errors():
    assert validate_order(_o(sku=None))
    assert validate_order(_o(quantity="5"))
    assert len(validate_order(_o(sku="x", quantity=0, region="ZZ", priority=9))) == 4


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,NA,1\no2,XYZ9999,5,EU,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "NA", 1),
        Order("o2", "XYZ9999", 5, "EU", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    for bad in (
        "id,sku\no1,ABC123\n",
        "id,sku,quantity,region,priority\no1,ABC123,two,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,2,NA,x\n",
        "id,sku,quantity,region,priority\no1,ABC123,2\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_schema():
    import re
    from pathlib import Path
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    hi = int(re.search(r"quantity BETWEEN 1 AND (\d+)", schema).group(1))
    assert max_quantity() == hi
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk_fits_unchanged():
    o = _o(quantity=max_quantity())
    out = split_bulk(o)
    assert out == [o] and out[0] is o


def test_split_bulk_splits():
    lim = max_quantity()
    o = _o(id="big", quantity=2 * lim + 7, region="LATAM", priority=2)
    out = split_bulk(o)
    assert [p.id for p in out] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in out] == [lim, lim, 7]
    assert sum(p.quantity for p in out) == o.quantity
    assert all(p.sku == o.sku and p.region == "LATAM" and p.priority == 2 for p in out)
    assert all(validate_order(p) == [] for p in out)
    assert o.quantity == 2 * lim + 7 and o.id == "big"
    assert len(split_bulk(_o(quantity=lim + 1))) == 2
    assert len(split_bulk(_o(quantity=2 * lim))) == 2


def test_regions_match_schema():
    import re
    from pathlib import Path
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    body = re.search(r"region IN \(([^)]*)\)", schema).group(1)
    assert set(REGIONS) == set(re.findall(r"'([^']+)'", body))
    assert isinstance(REGIONS, tuple)
    for r in REGIONS:
        assert validate_order(_o(region=r)) == []


def test_split_bulk_500_returns_two_orders():
    out = split_bulk(_o(id="b500", quantity=500))
    assert len(out) == 2
    assert [p.quantity for p in out] == [250, 250]
