import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_order_str():
    assert str(_order(id="o7", quantity=4, sku="ABC123", region="EU", priority=2)) == (
        "Order o7: 4 x ABC123 to EU (priority 2)"
    )


def test_order_repr_is_unambiguous():
    order = _order(id="o7", quantity=4)
    assert repr(order) == (
        "Order(id='o7', sku='ABC123', quantity=4, region='NA', priority=0)"
    )
    assert eval(repr(order), {"Order": Order}) == order


def test_orders_from_csv_parses_rows():
    text = (
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,4,EU,2\n"
        "o2,ABCDEF,99,NA,\n"
    )
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 99, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_bom():
    assert orders_from_csv("﻿id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\n", "sku,id,quantity,region,priority\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"accepted bad header: {text!r}")


def test_orders_from_csv_rejects_bad_rows_with_line_number():
    header = "id,sku,quantity,region,priority\n"
    for body in ("o1,ABC123,4.5,EU,0\n", "o1,ABC123,,EU,0\n", "o1,ABC123,4,EU,x\n",
                 "o1,ABC123,4,EU\n", "o1,ABC123,4,EU,0,extra\n"):
        try:
            orders_from_csv(header + "o0,ABC123,1,NA,0\n" + body)
        except ValueError as exc:
            assert str(exc).startswith("line 3:"), str(exc)
            continue
        raise AssertionError(f"accepted bad row: {body!r}")


def _order(**overrides):
    fields = {"id": "o1", "sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_sku_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 5)) != []
    assert validate_order(_order(sku="A" * 17)) != []
    assert validate_order(_order(sku="")) != []


def test_validate_quantity_boundaries():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-1)) != []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = _order(quantity=5)
    assert split_bulk(small)[0] is small


def test_split_bulk_leaves_non_integer_quantity_for_validation():
    order = _order(quantity="999")
    assert split_bulk(order) == [order]


def test_split_bulk_splits_into_database_sized_rows():
    schema = SCHEMA.read_text()
    order = _order(id="b9", sku="ABCDEF12", quantity=251, region="LATAM", priority=2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["b9-1", "b9-2"]
    assert [p.quantity for p in pieces] == [250, 1]
    assert sum(p.quantity for p in pieces) == 251
    for piece in pieces:
        assert (piece.sku, piece.region, piece.priority) == ("ABCDEF12", "LATAM", 2)
        assert validate_order(piece) == []
        assert _db_accepts(schema, piece.sku, piece.quantity, piece.region, piece.priority)


def test_split_bulk_exact_multiple_and_large_order():
    pieces = split_bulk(_order(id="x", quantity=750))
    assert [p.quantity for p in pieces] == [250, 250, 250]
    assert [p.id for p in pieces] == ["x-1", "x-2", "x-3"]
    assert sum(p.quantity for p in split_bulk(_order(quantity=1000))) == 1000


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_regions_match_schema_check():
    import re
    from orders.validate import REGIONS

    match = re.search(r"region\s+IN\s*\(([^)]*)\)", SCHEMA.read_text())
    assert match, "region CHECK not found in schema"
    schema_regions = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == schema_regions, (REGIONS, schema_regions)


def test_validate_region_is_exact():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", " NA", "XX", "", "AP AC"):
        assert validate_order(_order(region=region)) != []


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_order(priority=priority)) != []


def test_validate_rejects_null_fields():
    for field in ("sku", "quantity", "region", "priority"):
        errors = validate_order(_order(**{field: None}))
        assert errors == [f"{field} is required"], errors


def test_validate_rejects_non_declared_types():
    # SQLite would coerce these; the app rejects them on purpose.
    assert validate_order(_order(quantity="5")) != []
    assert validate_order(_order(quantity=5.5)) != []
    assert validate_order(_order(quantity=True)) != []
    assert validate_order(_order(priority=1.0)) != []
    assert validate_order(_order(priority=True)) != []
    assert validate_order(_order(sku=123456)) != []
    assert validate_order(_order(region=1)) != []


def test_validate_collects_all_errors():
    errors = validate_order(_order(sku="A", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_schema_database():
    # Ground truth: the real CHECK constraints in db/schema.sql. For values of
    # the declared types, the app must accept exactly what the database accepts.
    schema = SCHEMA.read_text()
    skus = ["", "A" * 5, "A" * 6, "A" * 16, "A" * 17, "é" * 6, "\U0001F600" * 6, "ABC 12"]
    quantities = [-1, 0, 1, 50, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", " NA", "XX", ""]
    priorities = [-1, 0, 1, 2, 3]
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    db_ok = _db_accepts(schema, sku, quantity, region, priority)
                    app_ok = validate_order(_order(sku=sku, quantity=quantity,
                                                   region=region, priority=priority)) == []
                    assert app_ok == db_ok, (sku, quantity, region, priority, db_ok, app_ok)


def _db_accepts(schema, sku, quantity, region, priority):
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(schema)
        con.execute("INSERT INTO orders VALUES (?, ?, ?, ?, ?)",
                    ("o", sku, quantity, region, priority))
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        con.close()
