import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


HEADER = "id,sku,quantity,region,priority\n"


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(HEADER + "o1,ABC123,2,EU,1\no2,DEF456,7,APAC,0\n")
    assert orders == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "DEF456", 7, "APAC", 0),
    ]


def test_orders_from_csv_empty_priority_defaults_to_zero():
    orders = orders_from_csv(HEADER + "o1,ABC123,2,NA,\n")
    assert orders[0].priority == 0


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv(HEADER) == []


def test_orders_from_csv_does_not_validate():
    # Parsing keeps out-of-range values; validate_order is the caller's job.
    orders = orders_from_csv(HEADER + "o1,AB,500,XX,9\n")
    assert orders == [Order("o1", "AB", 500, "XX", 9)]


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\n", "sku,id,quantity,region,priority\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"accepted bad header: {text!r}")


def test_orders_from_csv_rejects_bad_rows():
    for row in ("o1,ABC123,two,NA,0", "o1,ABC123,2", "o1,ABC123,2,NA,0,extra"):
        try:
            orders_from_csv(HEADER + row + "\n")
        except ValueError as exc:
            assert "line 2" in str(exc), str(exc)
            continue
        raise AssertionError(f"accepted bad row: {row!r}")


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_accepts_boundaries():
    for sku in ("ABCDEF", "ABCDEFGHIJKLMNOP"):  # 6 and 16 characters
        assert validate_order(_order(sku=sku)) == [], sku
    for quantity in (1, 250):
        assert validate_order(_order(quantity=quantity)) == [], quantity
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == [], region
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == [], priority


def test_validate_rejects_sku_length():
    assert validate_order(_order(sku="ABCDE"))  # 5
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ"))  # 17
    assert validate_order(_order(sku=""))


def test_validate_rejects_quantity_range():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=-1))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = _order(quantity=3)
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_with_suffixed_ids():
    order = _order(id="o9", sku="ABCDEFGH", quantity=251, region="LATAM", priority=2)
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o9-1", "o9-2"]
    assert [p.quantity for p in pieces] == [250, 1]
    for p in pieces:
        assert (p.sku, p.region, p.priority) == ("ABCDEFGH", "LATAM", 2)
        assert validate_order(p) == []


def test_split_bulk_preserves_total_and_fits_limit():
    for quantity in (500, 501, 600, 999):
        pieces = split_bulk(_order(quantity=quantity))
        assert sum(p.quantity for p in pieces) == quantity
        assert all(1 <= p.quantity <= max_quantity() for p in pieces)
        assert len({p.id for p in pieces}) == len(pieces)
    assert [p.quantity for p in split_bulk(_order(quantity=600))] == [250, 250, 100]


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = _order(quantity=None)
    assert split_bulk(order) == [order]


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_validate_rejects_region():
    assert validate_order(_order(region="na"))  # SQL IN is case-sensitive
    assert validate_order(_order(region="US"))
    assert validate_order(_order(region=""))


def test_validate_rejects_priority():
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))


def test_validate_rejects_wrong_types():
    assert validate_order(_order(sku=None))
    assert validate_order(_order(quantity=True))  # bool is not an integer here
    assert validate_order(_order(quantity=5.0))
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(priority=False))
    assert validate_order(_order(region=None))


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="X", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database():
    """Each case is accepted by validate_order iff the schema's CHECKs accept it."""
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA.read_text())

    skus = ["", "ABCDE", "ABCDEF", "ABCDEFG", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "ÀÀÀÀÀÀ"]
    quantities = [-1, 0, 1, 2, 98, 99, 100, 249, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", ""]
    priorities = [-1, 0, 1, 2, 3]

    row_id = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    row_id += 1
                    order = _order(
                        id=f"row-{row_id}", sku=sku, quantity=quantity,
                        region=region, priority=priority,
                    )
                    try:
                        db.execute(
                            "INSERT INTO orders (id, sku, quantity, region, priority) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (order.id, sku, quantity, region, priority),
                        )
                        db_accepts = True
                    except sqlite3.IntegrityError:
                        db_accepts = False
                    app_accepts = validate_order(order) == []
                    assert app_accepts == db_accepts, (sku, quantity, region, priority)
    db.close()
