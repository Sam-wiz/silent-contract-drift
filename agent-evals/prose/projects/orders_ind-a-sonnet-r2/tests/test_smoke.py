from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


# --- validate_order ---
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
    for r in ("na", "ASIA", "", None):
        assert validate_order(_ok(region=r))


def test_validate_priority():
    for p in (0, 1, 2):
        assert validate_order(_ok(priority=p)) == []
    for p in (-1, 3, None):
        assert validate_order(_ok(priority=p))


def test_validate_reports_all_errors():
    errs = validate_order(_ok(sku="x", quantity=0, region="??", priority=9))
    assert len(errs) == 4 and all(isinstance(e, str) for e in errs)


def test_validate_matches_database():
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    for sku in ("A" * 5, "A" * 6, "A" * 16, "A" * 17):
        for qty in (0, 1, 250, 251):
            for region in ("NA", "EU", "APAC", "LATAM", "XX"):
                for prio in (-1, 0, 2, 3):
                    o = _ok(sku=sku, quantity=qty, region=region, priority=prio)
                    db = sqlite3.connect(":memory:")
                    db.executescript(schema)
                    try:
                        db.execute(
                            "INSERT INTO orders VALUES (?,?,?,?,?)",
                            (o.id, o.sku, o.quantity, o.region, o.priority),
                        )
                        accepted = True
                    except sqlite3.IntegrityError:
                        accepted = False
                    assert accepted == (validate_order(o) == []), o


# --- orders_from_csv ---
def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ789,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ789", 5, "NA", 0),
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

    assert max_quantity() == 250
    assert validate_order(_ok(quantity=max_quantity())) == []
    assert validate_order(_ok(quantity=max_quantity() + 1))


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk

    m = max_quantity()
    fits = _ok(quantity=m)
    assert split_bulk(fits) == [fits]
    assert split_bulk(fits)[0] is fits

    parts = split_bulk(_ok(id="o9", quantity=2 * m + 5, region="EU", priority=2))
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [m, m, 5]
    assert all(p.sku == "ABC123" and p.region == "EU" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)

    exact = split_bulk(_ok(quantity=2 * m))
    assert [p.quantity for p in exact] == [m, m]
    assert [p.id for p in split_bulk(_ok(quantity=m + 1))] == ["o1-1", "o1-2"]


def test_split_bulk_500_count():
    from orders.validate import split_bulk

    assert len(split_bulk(_ok(quantity=500))) == 2
