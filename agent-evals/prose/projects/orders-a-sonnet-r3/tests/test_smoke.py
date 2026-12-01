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
    assert validate_order(Order("o", "ABC123", 5, "EU")) == []  # default priority


def test_validate_sku_length_bounds():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=""))


def test_validate_sku_is_not_normalized():
    # The database sees the raw value: padding counts toward length.
    assert validate_order(_o(sku=" ABC12 ")) == []
    assert validate_order(_o(sku="abc123")) == []


def test_validate_quantity_bounds():
    for bad in (0, -1, 251):
        assert validate_order(_o(quantity=bad)), bad
    for good in (1, 50, 250):
        assert validate_order(_o(quantity=good)) == [], good


def test_validate_region():
    for good in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=good)) == []
    for bad in ("na", "latam", "MEA", "", "NA "):
        assert validate_order(_o(region=bad)), bad


def test_validate_priority():
    for good in (0, 1, 2):
        assert validate_order(_o(priority=good)) == []
    for bad in (-1, 3):
        assert validate_order(_o(priority=bad)), bad


def test_validate_nulls_rejected():
    for field in ("sku", "quantity", "region", "priority"):
        assert validate_order(_o(**{field: None})), field


def test_validate_collects_all_errors():
    errs = validate_order(_o(sku="x", quantity=0, region="??", priority=9))
    assert len(errs) == 4
    assert all(isinstance(e, str) for e in errs)


def test_validate_matches_sqlite():
    import itertools
    import sqlite3
    from pathlib import Path

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    skus = ["", "A" * 5, "A" * 6, "A" * 16, "A" * 17, " ABC12 "]
    quantities = [0, 1, 250, 251, -5]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "MEA", ""]
    priorities = [-1, 0, 1, 2, 3]
    for sku, q, r, p in itertools.product(skus, quantities, regions, priorities):
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        try:
            db.execute("INSERT INTO orders VALUES ('x', ?, ?, ?, ?)", (sku, q, r, p))
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        app_ok = validate_order(_o(sku=sku, quantity=q, region=r, priority=p)) == []
        assert app_ok == db_ok, (sku, q, r, p)


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 4, "EU", 1)
    assert str(o) == "Order o1: 4 x ABC123 (EU, priority 1)"
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=1)"
    assert eval(repr(o)) == o


def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,1\no2,XYZ9876,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 1),
        Order("o2", "XYZ9876", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv

    for text in ("id,sku\no1,ABC123\n", "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            pass
        else:
            raise AssertionError(text)


def test_max_quantity_matches_schema():
    import re
    from pathlib import Path

    from orders.validate import max_quantity

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"quantity\s+INTEGER[^,]*BETWEEN\s+(\d+)\s+AND\s+(\d+)", schema)
    assert max_quantity() == int(m.group(2)) == 250
    assert validate_order(_o(quantity=max_quantity())) == []
    assert validate_order(_o(quantity=max_quantity() + 1))


def test_split_bulk():
    import sqlite3
    from pathlib import Path

    from orders.validate import max_quantity, split_bulk

    limit = max_quantity()
    fits = _o(quantity=limit)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    for qty in (limit + 1, limit * 2, limit * 2 + 1, limit * 3 - 1, 1000):
        big = _o(id="big", quantity=qty, region="LATAM", priority=2)
        parts = split_bulk(big)
        assert [p.id for p in parts] == [f"big-{i}" for i in range(1, len(parts) + 1)]
        assert sum(p.quantity for p in parts) == qty
        assert len(parts) == -(-qty // limit)
        assert all(validate_order(p) == [] for p in parts)
        assert all((p.sku, p.region, p.priority) == (big.sku, "LATAM", 2) for p in parts)
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        for p in parts:
            db.execute(
                "INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                (p.id, p.sku, p.quantity, p.region, p.priority),
            )
    assert big.quantity == 1000  # original untouched


def test_regions_match_schema():
    import re
    from pathlib import Path

    from orders.validate import REGIONS

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"region\s+TEXT[^,]*?IN\s*\(([^)]*)\)", schema)
    assert set(re.findall(r"'([^']*)'", m.group(1))) == set(REGIONS)
    assert isinstance(REGIONS, tuple)


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(_o(id="b", quantity=500))) == 2
