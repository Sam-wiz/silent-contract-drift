from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


# --- validate_order -------------------------------------------------------
import itertools
import sqlite3
from pathlib import Path

from orders.validate import validate_order


def _o(sku="ABC123", quantity=1, region="NA", priority=0):
    return Order("o1", sku, quantity, region, priority)


def test_validate_accepts_valid():
    assert validate_order(_o()) == []
    assert validate_order(_o(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []


def test_validate_sku_length():
    assert validate_order(_o(sku="A" * 5))
    assert validate_order(_o(sku="A" * 6)) == []
    assert validate_order(_o(sku="A" * 16)) == []
    assert validate_order(_o(sku="A" * 17))
    assert validate_order(_o(sku=None))


def test_validate_quantity():
    assert validate_order(_o(quantity=0))
    assert validate_order(_o(quantity=1)) == []
    assert validate_order(_o(quantity=250)) == []
    assert validate_order(_o(quantity=251))
    assert validate_order(_o(quantity=-1))
    assert validate_order(_o(quantity=None))


def test_validate_region():
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_o(region=r)) == []
    for r in ("na", "AP", "latam", "", None):
        assert validate_order(_o(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_o(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_o(priority=p))


def test_validate_reports_every_error():
    assert len(validate_order(_o(sku="x", quantity=0, region="??", priority=9))) == 4


def test_validate_matches_database():
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    skus = ["A" * n for n in (0, 5, 6, 16, 17)]
    quantities = [-1, 0, 1, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "latam", ""]
    priorities = [-1, 0, 1, 2, 3]
    for sku, qty, region, prio in itertools.product(skus, quantities, regions, priorities):
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        try:
            db.execute("INSERT INTO orders VALUES ('o', ?, ?, ?, ?)", (sku, qty, region, prio))
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        assert (validate_order(_o(sku, qty, region, prio)) == []) == db_ok, (sku, qty, region, prio)


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 4, "EU", 1)
    assert str(o) == "Order o1: 4 x ABC123 [EU, priority 1]"
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,1\no2,XYZ9999,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 1),
        Order("o2", "XYZ9999", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv

    for bad in ("id,sku\no1,ABC123\n", "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n"):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError("expected ValueError")


def test_max_quantity():
    from orders.validate import max_quantity

    m = max_quantity()
    assert m == 250
    assert validate_order(_o(quantity=m)) == []
    assert validate_order(_o(quantity=m + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk

    m = max_quantity()
    fits = _o(quantity=m)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    big = Order("o9", "ABC123", 2 * m + 5, "EU", 1)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [m, m, 5]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == ("ABC123", "EU", 1) for p in parts)

    exact = split_bulk(Order("o8", "ABC123", 2 * m, "NA"))
    assert [p.quantity for p in exact] == [m, m]

    bad = _o(quantity=None)
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_count():
    from orders.validate import split_bulk

    assert len(split_bulk(Order("o5", "ABC123", 500, "NA"))) == 2
