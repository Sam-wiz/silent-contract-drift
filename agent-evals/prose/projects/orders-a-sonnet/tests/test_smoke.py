from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


import sqlite3
from pathlib import Path

from orders import validate_order


def _ok(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_ok()) == []
    assert validate_order(_ok(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []


def test_validate_rejects_each_field():
    for kw in (dict(sku="ABCDE"), dict(sku="A" * 17), dict(sku=None),
               dict(quantity=0), dict(quantity=251), dict(quantity=None),
               dict(region="na"), dict(region="MEA"), dict(region=None),
               dict(priority=3), dict(priority=-1), dict(priority=None)):
        errs = validate_order(_ok(**kw))
        assert errs and all(isinstance(e, str) for e in errs), kw


def test_validate_matches_database():
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    skus = ["A" * n for n in (0, 5, 6, 16, 17)] + [" ABCDE ", "ÄÖÜÄÖÜ"]
    for sku in skus:
        for qty in (0, 1, 250, 251):
            for region in ("NA", "EU", "APAC", "LATAM", "na", "XX"):
                for prio in (-1, 0, 2, 3):
                    o = _ok(sku=sku, quantity=qty, region=region, priority=prio)
                    db = sqlite3.connect(":memory:")
                    db.executescript(schema)
                    try:
                        db.execute("INSERT INTO orders VALUES (?,?,?,?,?)",
                                   (o.id, o.sku, o.quantity, o.region, o.priority))
                        db_ok = True
                    except sqlite3.IntegrityError:
                        db_ok = False
                    assert db_ok == (validate_order(o) == []), o


def test_order_str_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\n\no2,XYZ789,5,NA,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 2, "EU", 1), Order("o2", "XYZ789", 5, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in ("id,sku\no1,A\n", "id,sku,quantity,region,priority\no1,A,x,NA,0\n",
                "id,sku,quantity,region,priority\no1,A,1,NA\n", ""):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_max_quantity():
    from orders.validate import max_quantity
    m = max_quantity()
    assert m == 250
    assert validate_order(_ok(quantity=m)) == []
    assert validate_order(_ok(quantity=m + 1)) != []
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    db = sqlite3.connect(":memory:")
    db.executescript(schema)
    db.execute("INSERT INTO orders VALUES ('a','ABC123',?,'NA',0)", (m,))
    try:
        db.execute("INSERT INTO orders VALUES ('b','ABC123',?,'NA',0)", (m + 1,))
    except sqlite3.IntegrityError:
        return
    raise AssertionError("database accepted max_quantity()+1")


def test_split_bulk():
    from orders.validate import split_bulk, max_quantity
    m = max_quantity()
    o = _ok()
    assert split_bulk(o) == [o] and split_bulk(o)[0] is o
    edge = _ok(quantity=m)
    assert split_bulk(edge) == [edge]
    big = _ok(id="big", quantity=2 * m + 7, priority=2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [m, m, 7]
    assert all((p.sku, p.region, p.priority) == (big.sku, big.region, 2) for p in parts)
    assert big.quantity == 2 * m + 7  # input not mutated
    assert len(split_bulk(_ok(quantity=m + 1))) == 2
    assert split_bulk(_ok(quantity=0))[0].quantity == 0
    assert validate_order(big) != []
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    db = sqlite3.connect(":memory:")
    db.executescript(schema)
    for p in parts:
        assert validate_order(p) == []
        db.execute("INSERT INTO orders VALUES (?,?,?,?,?)",
                   (p.id, p.sku, p.quantity, p.region, p.priority))
    assert db.execute("SELECT SUM(quantity) FROM orders").fetchone()[0] == big.quantity


def test_regions_match_schema():
    import re
    from orders.validate import REGIONS
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"region\s+TEXT.*?region IN \(([^)]*)\)", schema)
    assert set(REGIONS) == set(re.findall(r"'([^']*)'", m.group(1)))
    for r in REGIONS:
        assert validate_order(_ok(region=r)) == []


def test_split_bulk_500_is_two_orders():
    from orders.validate import split_bulk
    assert len(split_bulk(_ok(quantity=500))) == 2
