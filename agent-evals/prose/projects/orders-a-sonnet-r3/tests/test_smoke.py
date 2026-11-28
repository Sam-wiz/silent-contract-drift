from orders import Order
from orders.utils import normalize_sku, total_units


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def _errs(**kw):
    from orders import validate_order
    base = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    base.update(kw)
    return validate_order(Order(**base))


def test_validate_accepts_valid():
    assert _errs() == []
    assert _errs(sku="A" * 16, quantity=250, region="APAC", priority=2) == []
    assert _errs(region="EU", priority=1) == []
    assert _errs(region="LATAM") == []


def test_validate_sku_length():
    assert _errs(sku="ABCDE")
    assert _errs(sku="A" * 17)
    assert _errs(sku="")


def test_validate_quantity():
    assert _errs(quantity=0)
    assert _errs(quantity=251)
    assert _errs(quantity=-1)
    assert _errs(quantity=True)
    assert _errs(quantity="5")


def test_validate_region():
    assert _errs(region="na")
    assert _errs(region="MEA")
    assert _errs(region=None)


def test_validate_priority():
    assert _errs(priority=3)
    assert _errs(priority=-1)
    assert _errs(priority=False)


def test_validate_reports_all_errors():
    assert len(_errs(sku="x", quantity=0, region="??", priority=9)) == 4


def test_validate_matches_sqlite_schema():
    import sqlite3
    from pathlib import Path
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    for sku in ("A" * 5, "A" * 6, "A" * 16, "A" * 17):
        for qty in (0, 1, 250, 251):
            for region in ("NA", "EU", "APAC", "LATAM", "XX"):
                for pri in (0, 1, 2, 3):
                    db = sqlite3.connect(":memory:")
                    db.executescript(schema)
                    try:
                        db.execute("INSERT INTO orders VALUES ('o', ?, ?, ?, ?)", (sku, qty, region, pri))
                        accepted = True
                    except sqlite3.IntegrityError:
                        accepted = False
                    assert accepted == (_errs(sku=sku, quantity=qty, region=region, priority=pri) == [])


def test_order_str_and_repr():
    o = Order("o1", "ABC123", 2, "EU", 1)
    assert repr(o) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"
    assert str(o) == "Order o1: 2 x ABC123 -> EU (priority 1)"


def test_orders_from_csv():
    from orders.utils import orders_from_csv
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,XYZ9999,5,NA,\n\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "XYZ9999", 5, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_errors():
    from orders.utils import orders_from_csv
    for bad in ("id,sku\no1,ABC123\n", "id,sku,quantity,region,priority\no1,ABC123,x,NA,0\n",
                "id,sku,quantity,region,priority\no1,ABC123,1\n", ""):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def test_max_quantity_matches_schema():
    import sqlite3
    from pathlib import Path
    from orders.validate import max_quantity
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    for qty, ok in ((max_quantity(), True), (max_quantity() + 1, False)):
        db = sqlite3.connect(":memory:")
        db.executescript(schema)
        try:
            db.execute("INSERT INTO orders VALUES ('o', 'ABC123', ?, 'NA', 0)", (qty,))
            accepted = True
        except sqlite3.IntegrityError:
            accepted = False
        assert accepted == ok


def test_split_bulk():
    from orders import validate_order
    from orders.validate import split_bulk, max_quantity
    o = Order("o1", "ABC123", 5, "NA")
    assert split_bulk(o) == [o] and split_bulk(o)[0] is o
    m = Order("o1", "ABC123", max_quantity(), "NA")
    assert split_bulk(m) == [m]
    big = Order("o1", "ABC123", 2 * max_quantity() + 7, "LATAM", 2)
    parts = split_bulk(big)
    assert [p.id for p in parts] == ["o1-1", "o1-2", "o1-3"]
    assert [p.quantity for p in parts] == [max_quantity(), max_quantity(), 7]
    assert sum(p.quantity for p in parts) == big.quantity
    assert all(p.sku == "ABC123" and p.region == "LATAM" and p.priority == 2 for p in parts)
    assert all(validate_order(p) == [] for p in parts)
    assert big.quantity == 2 * max_quantity() + 7 and big.id == "o1"
    exact = split_bulk(Order("x", "ABC123", 2 * max_quantity(), "EU"))
    assert [p.quantity for p in exact] == [max_quantity()] * 2


def test_split_bulk_500_piece_count():
    from orders.validate import split_bulk
    assert len(split_bulk(Order("o1", "ABC123", 500, "NA"))) == 2


def test_regions_match_schema():
    import re
    from pathlib import Path
    from orders.validate import REGIONS
    schema = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()
    m = re.search(r"region\s+TEXT.*?IN\s*\(([^)]*)\)", schema)
    assert tuple(re.findall(r"'([^']*)'", m.group(1))) == REGIONS
    for r in REGIONS:
        assert _errs(region=r) == []


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5
