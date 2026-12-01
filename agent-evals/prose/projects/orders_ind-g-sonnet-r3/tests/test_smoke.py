from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


# --- validate_order ---------------------------------------------------------
import itertools
import sqlite3
from pathlib import Path

from orders import validate_order


def _ok(**kw):
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return validate_order(Order(**base)) == []


def test_validate_valid_order():
    assert validate_order(Order("o1", "ABC123", 10, "APAC", 2)) == []


def test_validate_boundaries():
    assert _ok(sku="A" * 6) and _ok(sku="A" * 16)
    assert not _ok(sku="A" * 5) and not _ok(sku="A" * 17)
    assert _ok(quantity=1) and _ok(quantity=250)
    assert not _ok(quantity=0) and not _ok(quantity=251)
    for r in ("NA", "EU", "APAC", "LATAM"):
        assert _ok(region=r)
    assert not _ok(region="na") and not _ok(region="") and not _ok(region="MARS")
    for p in (0, 1, 2):
        assert _ok(priority=p)
    assert not _ok(priority=3) and not _ok(priority=-1)


def test_validate_nulls_and_types():
    assert not _ok(sku=None) and not _ok(quantity=None)
    assert not _ok(region=None) and not _ok(priority=None)
    assert not _ok(quantity=True) and not _ok(quantity="5")


def test_validate_reports_all_errors_as_strings():
    errs = validate_order(Order("o1", "AB", 0, "XX", 9))
    assert len(errs) == 4 and all(isinstance(e, str) for e in errs)


def test_validate_matches_database():
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    skus = ["A" * n for n in (0, 5, 6, 12, 16, 17)] + [" ABCDE ", "ÄÖÜÄÖÜ"]
    quantities = [0, 1, 50, 99, 100, 250, 251, -1]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "", "MARS"]
    priorities = [0, 1, 2, 3, -1]
    for sku, qty, region, prio in itertools.product(skus, quantities, regions, priorities):
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        try:
            db.execute("INSERT INTO orders VALUES ('o', ?, ?, ?, ?)", (sku, qty, region, prio))
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        app_ok = validate_order(Order("o", sku, qty, region, prio)) == []
        assert app_ok == db_ok, (sku, qty, region, prio, db_ok)


# --- orders_from_csv --------------------------------------------------------
def test_orders_from_csv():
    from orders.utils import orders_from_csv

    text = "id,sku,quantity,region,priority\no1,ABC123,5,EU,1\no2,XYZ9999,10,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 5, "EU", 1),
        Order("o2", "XYZ9999", 10, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv

    for bad in (
        "id,sku,quantity,region\no1,ABC123,5,EU\n",
        "id,sku,quantity,region,priority\no1,ABC123,x,EU,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,5,EU\n",
        "id,sku,quantity,region,priority\no1,ABC123,5,EU,0,9\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_schema_and_validator():
    import re

    from orders.validate import max_quantity

    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    assert max_quantity() == int(re.search(r"quantity BETWEEN 1 AND (\d+)", schema).group(1))
    assert _ok(quantity=max_quantity()) and not _ok(quantity=max_quantity() + 1)


def test_split_bulk():
    from orders.validate import max_quantity, split_bulk

    m = max_quantity()
    fits = Order("o1", "ABC123", m, "NA", 1)
    assert split_bulk(fits) == [fits]

    big = Order("o1", "ABC123", 2 * m + 5, "EU", 2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [m, m, 5]
    assert all(validate_order(p) == [] for p in parts)
    assert all((p.sku, p.region, p.priority) == ("ABC123", "EU", 2) for p in parts)
    assert big.id == "o1" and big.quantity == 2 * m + 5  # input not mutated

    assert [p.quantity for p in split_bulk(Order("o", "ABC123", m + 1, "NA"))] == [m, 1]
    bad = Order("o", "ABC123", 0, "NA")
    assert split_bulk(bad) == [bad]


def test_split_bulk_500_gives_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 2
