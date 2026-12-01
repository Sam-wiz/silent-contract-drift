import re
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = (Path(__file__).parent.parent / "db" / "schema.sql").read_text()


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order) -> bool:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_valid_order_has_no_errors():
    assert validate_order(_order()) == []


def test_max_quantity_matches_schema():
    match = re.search(r"quantity\s+INTEGER.*?BETWEEN\s+1\s+AND\s+(\d+)", SCHEMA)
    assert match, "quantity CHECK not found in db/schema.sql"
    assert max_quantity() == int(match.group(1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    assert split_bulk(order) == [order]
    assert split_bulk(order)[0] is order
    assert split_bulk(_order(quantity=1)) == [_order(quantity=1)]


def test_split_bulk_splits_over_limit_into_accepted_rows():
    limit = max_quantity()
    order = _order(id="big", quantity=2 * limit + 10, sku="ABCDEFGH", region="LATAM", priority=2)
    pieces = split_bulk(order)

    assert [p.id for p in pieces] == ["big-1", "big-2", "big-3"]
    assert [p.quantity for p in pieces] == [limit, limit, 10]
    assert sum(p.quantity for p in pieces) == order.quantity
    for piece in pieces:
        assert piece.sku == "ABCDEFGH" and piece.region == "LATAM" and piece.priority == 2
        assert validate_order(piece) == []
        assert _db_accepts(piece)


def test_split_bulk_exact_multiple_has_no_remainder():
    limit = max_quantity()
    pieces = split_bulk(_order(id="x", quantity=2 * limit))
    assert [p.quantity for p in pieces] == [limit, limit]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_leaves_invalid_quantity_for_validation():
    for quantity in (None, 0, "300", 1.5):
        order = _order(quantity=quantity)
        assert split_bulk(order) == [order]
        assert validate_order(order)


def test_sku_length_bounds():
    assert validate_order(_order(sku="ABCDEF")) == []        # 6 is the minimum
    assert validate_order(_order(sku="A" * 16)) == []        # 16 is the maximum
    assert validate_order(_order(sku="ABCDE"))               # 5 is too short
    assert validate_order(_order(sku="A" * 17))              # 17 is too long


def test_sku_nul_truncates_length_like_sqlite():
    # SQLite's length() stops at the first NUL, so this is 3 characters to the DB.
    assert validate_order(_order(sku="ABC\x00DEFGHIJ"))
    assert not _db_accepts(_order(sku="ABC\x00DEFGHIJ"))


def test_sku_required_and_string():
    assert validate_order(_order(sku=None))
    assert validate_order(_order(sku=123456))


def test_quantity_bounds():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=max_quantity() + 1))
    assert validate_order(_order(quantity=None))


def test_quantity_must_be_integer():
    assert validate_order(_order(quantity=5.5))
    assert validate_order(_order(quantity="5"))
    assert validate_order(_order(quantity=True))


def test_region_is_case_sensitive_enum():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    assert validate_order(_order(region="na"))
    assert validate_order(_order(region="MARS"))
    assert validate_order(_order(region=None))


def test_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))
    assert validate_order(_order(priority=None))
    assert validate_order(_order(priority=1.0))
    assert validate_order(_order(priority=True))


def test_collects_all_errors():
    errors = validate_order(_order(sku="X", quantity=0, region="MARS", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_matches_database_for_well_typed_values():
    skus = ["ABCDE", "ABCDEF", "A" * 16, "A" * 17, "ABC\x00DEFGHIJ"]
    quantities = [0, 1, max_quantity(), max_quantity() + 1]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "MARS"]
    priorities = [-1, 0, 1, 2, 3]
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _order(sku=sku, quantity=quantity, region=region, priority=priority)
                    app_ok = validate_order(order) == []
                    assert app_ok == _db_accepts(order), (sku, quantity, region, priority)
