import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(sku="ABC123", quantity=1, region="NA", priority=0):
    return Order("o1", sku, quantity, region, priority)


def _db_accepts(sku, quantity, region, priority):
    """Insert one row into a fresh copy of the real schema; True if SQLite accepts it."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            ("o1", sku, quantity, region, priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU")
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 0)"
    assert repr(order) == (
        "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=0)"
    )
    # repr shows None and non-str values distinctly from their text forms.
    assert repr(Order("o2", None, True, "NA", None)) == (
        "Order(id='o2', sku=None, quantity=True, region='NA', priority=None)"
    )


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_valid_order_has_no_errors():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="A" * 16, quantity=250, region="LATAM", priority=2)) == []


def test_sku_length_bounds():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 5))
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))


def test_sku_length_counts_characters_not_bytes():
    assert validate_order(_order(sku="é" * 6)) == []  # 6 characters, 12 UTF-8 bytes


def test_sku_length_stops_at_nul_like_sqlite():
    # SQLite's length() stops at the first NUL, so this is 3 characters to the DB.
    assert validate_order(_order(sku="ABC\x00DEFGHIJ"))
    # Trailing NUL: 6 characters to the DB, accepted.
    assert validate_order(_order(sku="ABCDEF\x00")) == []


def test_quantity_bounds():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))


def test_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "eu", "EU ", " NA", "APAC2", "", "US"):
        assert validate_order(_order(region=region)), region


def test_max_quantity_matches_schema():
    from orders.validate import max_quantity

    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))
    assert _db_accepts("ABC123", max_quantity(), "NA", 0)
    assert not _db_accepts("ABC123", max_quantity() + 1, "NA", 0)


def test_split_bulk_leaves_fitting_orders_unchanged():
    from orders.validate import split_bulk

    for qty in (1, 250):
        order = _order(quantity=qty)
        assert split_bulk(order) == [order]
        assert split_bulk(order)[0] is order


def test_split_bulk_splits_oversized_orders():
    from orders.validate import max_quantity, split_bulk

    limit = max_quantity()
    for qty in (251, 500, 501, 1000):
        order = _order(sku="BULK01", quantity=qty, region="LATAM", priority=2)
        pieces = split_bulk(order)
        assert [p.id for p in pieces] == [f"o1-{i}" for i in range(1, len(pieces) + 1)]
        assert sum(p.quantity for p in pieces) == qty
        assert all(1 <= p.quantity <= limit for p in pieces)
        assert all((p.sku, p.region, p.priority) == ("BULK01", "LATAM", 2) for p in pieces)
        for p in pieces:
            assert validate_order(p) == []
            assert _db_accepts(p.sku, p.quantity, p.region, p.priority)
    assert [p.quantity for p in split_bulk(_order(quantity=251))] == [250, 1]
    assert [p.quantity for p in split_bulk(_order(quantity=500))] == [250, 250]


def test_split_bulk_500_returns_two_orders():
    from orders.validate import split_bulk

    assert len(split_bulk(_order(quantity=500))) == 2


def test_priority_values():
    for prio in (0, 1, 2):
        assert validate_order(_order(priority=prio)) == []
    for prio in (-1, 3, 100):
        assert validate_order(_order(priority=prio)), prio


def test_nulls_are_rejected():
    assert validate_order(_order(sku=None))
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(region=None))
    assert validate_order(_order(priority=None))


def test_errors_are_human_readable_and_cumulative():
    errors = validate_order(_order(sku="ABC", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    assert any("sku" in e for e in errors)
    assert any("quantity" in e for e in errors)
    assert any("region" in e for e in errors)
    assert any("priority" in e for e in errors)


def test_non_integer_quantity_and_priority_rejected():
    # SQLite would coerce or store these; they are not intended inputs.
    for qty in (True, 5.0, 5.5, "5"):
        assert validate_order(_order(quantity=qty)), qty
    for prio in (True, 1.0, "1"):
        assert validate_order(_order(priority=prio)), prio


def test_non_text_sku_and_region_rejected():
    assert validate_order(_order(sku=123456))
    assert validate_order(_order(region=1))


def test_matches_database_on_boundaries():
    """Parity with the real schema: app and SQLite must agree on every case here."""
    skus = ["", "ABCDE", "ABCDEF", "A" * 12, "A" * 13, "é" * 6, "é" * 13,
            "ABC\x00DEFGHIJ", "ABCDEF\x00", None]
    quantities = [0, 1, 250, 251, -1, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "EU ", "US", "", None]
    priorities = [-1, 0, 1, 2, 3, None]
    for sku, qty, region, prio in itertools.product(skus, quantities, regions, priorities):
        app_ok = not validate_order(_order(sku=sku, quantity=qty, region=region, priority=prio))
        db_ok = _db_accepts(sku, qty, region, prio)
        assert app_ok == db_ok, (sku, qty, region, prio, app_ok, db_ok)


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,DEF456,1,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "DEF456", 1, "NA", 0),  # blank priority -> schema default 0
    ]


def test_orders_from_csv_keeps_values_as_written():
    text = 'id,sku,quantity,region,priority\nx," abc123 ",5,na,0\n'
    (order,) = orders_from_csv(text)
    assert order.sku == " abc123 "  # not normalized
    assert order.region == "na"  # not validated


def test_orders_from_csv_skips_blank_lines_and_handles_quotes():
    text = 'id,sku,quantity,region,priority\r\n\r\no1,"ABC,123",2,EU,1\r\n'
    assert orders_from_csv(text) == [Order("o1", "ABC,123", 2, "EU", 1)]


def test_orders_from_csv_header_only_is_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_input():
    header = "id,sku,quantity,region,priority\n"
    bad = [
        "",  # empty input
        "id,sku,quantity,region\no1,ABC123,1,NA\n",  # wrong header
        header + "o1,ABC123,many,NA,0\n",  # non-integer quantity
        header + "o1,ABC123,1,NA,high\n",  # non-integer priority
        header + "o1,ABC123,1,NA\n",  # too few fields
    ]
    for text in bad:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")
