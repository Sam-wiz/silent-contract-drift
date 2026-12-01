import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
    """Insert the order into a fresh in-memory copy of db/schema.sql."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(SCHEMA.read_text())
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


def test_sku_length_bounds():
    assert validate_order(_order(sku="ABCDEF")) == []
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP")) == []  # 16 chars
    assert validate_order(_order(sku="ABCDE"))  # 5 chars
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ"))  # 17 chars
    assert validate_order(_order(sku=""))


def test_quantity_bounds():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=100)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-5))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_quantity_must_be_integer():
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(quantity=5.0))
    assert validate_order(_order(quantity="5"))


def test_region_is_exact_and_case_sensitive():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    assert validate_order(_order(region="na"))
    assert validate_order(_order(region="US"))
    assert validate_order(_order(region=" EU"))


def test_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))


def test_required_fields_reported():
    errors = validate_order(_order(sku=None, quantity=None, region=None, priority=None))
    assert len(errors) == 4
    assert all("required" in e for e in errors)


def test_missing_attributes_reported():
    assert len(validate_order(object())) == 4


def test_every_error_is_a_string():
    errors = validate_order(_order(sku="x", quantity=0, region="X", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_split_bulk_500_gives_two_orders():
    assert len(split_bulk(_order(id="B500", quantity=500))) == 2


def test_matches_database_on_agreed_domain():
    # Strings for sku and region, ints for quantity and priority: the inputs
    # the Order model declares. Each must be accepted or rejected identically
    # by validate_order and by the real schema.
    skus = ["", "ABCDE", "ABCDEF", "ABCDEFGHIJKLM", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", "🙂" * 6, "🙂" * 16, "🙂" * 17]
    quantities = [-1, 0, 1, 99, 100, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "AP", "", "APACX"]
    priorities = [-1, 0, 1, 2, 3]

    cases = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _order(sku=sku, quantity=quantity, region=region, priority=priority)
                    app_ok = validate_order(order) == []
                    db_ok = _db_accepts(order)
                    assert app_ok == db_ok, (sku, quantity, region, priority, validate_order(order))
                    cases += 1
    assert cases == len(skus) * len(quantities) * len(regions) * len(priorities)
