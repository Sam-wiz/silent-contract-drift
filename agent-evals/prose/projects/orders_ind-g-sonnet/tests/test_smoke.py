from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


from orders import validate_order


def _order(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="A" * 16, quantity=250, region="APAC", priority=2)) == []
    assert validate_order(_order(region="EU", priority=1)) == []
    assert validate_order(_order(region="LATAM")) == []


def test_validate_sku_length_bounds():
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-5))
    assert validate_order(_order(quantity=None))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=r)) == []
    for r in ("na", "latam", "MEA", "", None):
        assert validate_order(_order(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_order(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_order(priority=p))


def test_validate_reports_all_errors():
    errs = validate_order(_order(sku="x", quantity=0, region="ZZ", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_validate_matches_database():
    import sqlite3
    from pathlib import Path

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    for sku in ("A" * 5, "A" * 6, "A" * 16, "A" * 17):
        for qty in (0, 1, 250, 251):
            for region in ("NA", "EU", "APAC", "LATAM", "XX"):
                for pri in (-1, 0, 1, 2, 3):
                    db = sqlite3.connect(":memory:")
                    db.executescript(schema)
                    try:
                        db.execute("INSERT INTO orders VALUES ('o', ?, ?, ?, ?)", (sku, qty, region, pri))
                        db_ok = True
                    except sqlite3.IntegrityError:
                        db_ok = False
                    app_ok = validate_order(_order(sku=sku, quantity=qty, region=region, priority=pri)) == []
                    assert app_ok == db_ok, (sku, qty, region, pri)


def test_order_repr_and_str():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 (EU, priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ9999,5,NA,\n\n"
    got = orders_from_csv(text)
    assert got == [Order("o1", "ABC123", 2, "EU", 1), Order("o2", "XYZ9999", 5, "NA", 0)]
    assert all(validate_order(o) == [] for o in got)


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv

    for bad in ("", "id,sku\no,ABC123", "id,sku,quantity,region,priority\no,ABC123,x,NA,0",
                "id,sku,quantity,region,priority\no,ABC123,1,NA"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_schema():
    import re
    from pathlib import Path

    from orders.validate import max_quantity

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"quantity BETWEEN \d+ AND (\d+)", schema)
    assert max_quantity() == int(m.group(1))
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk

    limit = max_quantity()
    fits = _order(quantity=limit)
    assert split_bulk(fits) == [fits]

    big = _order(id="o9", quantity=limit * 2 + 7, region="LATAM", priority=2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [limit, limit, 7]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == (big.sku, "LATAM", 2) for p in parts)
    assert big.id == "o9" and big.quantity == limit * 2 + 7

    assert [p.quantity for p in split_bulk(_order(quantity=limit + 1))] == [limit, 1]
    assert len(split_bulk(_order(quantity=limit * 2))) == 2

    for bad in (_order(quantity=limit + 1, region="XX"), _order(quantity=None), _order(quantity=0)):
        assert split_bulk(bad) == [bad]


def test_regions_match_schema():
    import re
    from pathlib import Path

    from orders.validate import REGIONS

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"region IN \(([^)]*)\)", schema)
    assert set(REGIONS) == set(re.findall(r"'([^']*)'", m.group(1)))
    for r in REGIONS:
        assert validate_order(_order(region=r)) == []


def test_split_bulk_500_returns_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(_order(quantity=500))) == 2
