from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


# --- validate_order ---------------------------------------------------------
import sqlite3
from pathlib import Path

from orders import validate_order


def _ok(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return Order(**base)


def test_validate_accepts_valid():
    assert validate_order(_ok()) == []


def test_validate_sku_bounds():
    assert validate_order(_ok(sku="A" * 5))
    assert validate_order(_ok(sku="A" * 6)) == []
    assert validate_order(_ok(sku="A" * 16)) == []
    assert validate_order(_ok(sku="A" * 17))
    assert validate_order(_ok(sku=None))


def test_validate_quantity_bounds():
    assert validate_order(_ok(quantity=0))
    assert validate_order(_ok(quantity=1)) == []
    assert validate_order(_ok(quantity=250)) == []
    assert validate_order(_ok(quantity=251))
    assert validate_order(_ok(quantity=None))
    assert validate_order(_ok(quantity="5"))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_ok(region=r)) == []
    for r in ("na", "AS", "", None):
        assert validate_order(_ok(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_ok(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_ok(priority=p))


def test_validate_reports_all_errors():
    assert len(validate_order(_ok(sku="x", quantity=0, region="??", priority=9))) == 4


def test_validate_matches_database():
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    cases = [
        _ok(sku=s, quantity=q, region=r, priority=p)
        for s in ("A" * 5, "A" * 6, "A" * 16, "A" * 17)
        for q in (0, 1, 250, 251)
        for r in ("NA", "EU", "APAC", "LATAM", "na", "XX")
        for p in (0, 1, 2, 3)
    ]
    for o in cases:
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        try:
            db.execute("INSERT INTO orders VALUES (?,?,?,?,?)",
                       (o.id, o.sku, o.quantity, o.region, o.priority))
            accepted = True
        except sqlite3.IntegrityError:
            accepted = False
        assert accepted == (validate_order(o) == []), o


def test_order_str_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ9999,5,NA,\n"
    assert orders_from_csv(text) == [Order("o1", "ABC123", 2, "EU", 1), Order("o2", "XYZ9999", 5, "NA", 0)]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in ("id,sku\no1,ABC123\n",
                "id,sku,quantity,region,priority\no1,ABC123,x,EU,1\n",
                "id,sku,quantity,region,priority\no1,ABC123,2,EU\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_max_quantity_matches_database():
    from orders.validate import max_quantity
    m = max_quantity()
    assert validate_order(_ok(quantity=m)) == []
    assert validate_order(_ok(quantity=m + 1))
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    assert f"BETWEEN 1 AND {m})" in schema


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk
    m = max_quantity()
    o = _ok(quantity=m)
    assert split_bulk(o) == [o]
    assert split_bulk(_ok(quantity=0)) == [_ok(quantity=0)]
    parts = split_bulk(_ok(id="big", quantity=2 * m + 7, priority=2, region="EU"))
    assert [p.id for p in parts] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in parts] == [m, m, 7]
    assert all(validate_order(p) == [] for p in parts)
    assert all(p.region == "EU" and p.priority == 2 and p.sku == "ABC123" for p in parts)
    assert [p.quantity for p in split_bulk(_ok(quantity=2 * m))] == [m, m]
    try:
        split_bulk(_ok(quantity=m + 1, region="XX"))
    except ValueError:
        pass
    else:
        raise AssertionError("expected ValueError")


def test_split_bulk_500_count():
    from orders.validate import split_bulk
    assert len(split_bulk(_ok(quantity=500))) == 2
