import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 (EU, priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\no2,ABCDEF,1,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_bad_input():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    for bad in (
        "",
        "id,sku,quantity,region\no1,ABC123,1,NA\n",
        "sku,id,quantity,region,priority\nABC123,o1,1,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,many,NA,0\n",
        "id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n",
        "id,sku,quantity,region,priority\no1,ABC123\n",
    ):
        try:
            orders_from_csv(bad)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {bad!r}")


def _valid(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_order():
    assert validate_order(_valid()) == []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _valid(quantity=max_quantity())
    parts = split_bulk(order)
    assert parts == [order]
    assert parts[0] is order


def test_split_bulk_splits_with_remainder():
    order = _valid(id="o9", quantity=max_quantity() + 1, priority=2)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o9-1", "o9-2"]
    assert [p.quantity for p in parts] == [max_quantity(), 1]
    assert all(p.sku == order.sku and p.region == order.region and p.priority == 2 for p in parts)


def test_split_bulk_quantity_500_returns_two_orders():
    parts = split_bulk(_valid(quantity=500))
    assert len(parts) == 2


def test_split_bulk_parts_are_valid_and_preserve_total():
    for quantity in (2 * max_quantity(), 3 * max_quantity() + 7, 501):
        order = _valid(quantity=quantity)
        parts = split_bulk(order)
        assert sum(p.quantity for p in parts) == quantity
        assert [p.id for p in parts] == [f"o1-{i}" for i in range(1, len(parts) + 1)]
        assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_leaves_other_invalid_orders_unchanged():
    for order in (_valid(quantity=0), _valid(quantity=None), _valid(quantity=True), _valid(quantity=5.0)):
        assert split_bulk(order) == [order]


def test_validate_sku_length_bounds():
    assert validate_order(_valid(sku="ABCDEF")) == []          # 6 chars
    assert validate_order(_valid(sku="A" * 12)) == []          # 12 chars
    assert validate_order(_valid(sku="A" * 16)) == []          # 16 chars
    assert validate_order(_valid(sku="ABCDE"))                 # 5 chars
    assert validate_order(_valid(sku="A" * 17))                # 17 chars
    assert validate_order(_valid(sku=""))


def test_validate_sku_must_be_str():
    assert validate_order(_valid(sku=None))
    assert validate_order(_valid(sku=123456))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250


def test_validate_quantity_bounds():
    assert validate_order(_valid(quantity=1)) == []
    assert validate_order(_valid(quantity=max_quantity())) == []
    assert validate_order(_valid(quantity=0))
    assert validate_order(_valid(quantity=max_quantity() + 1))
    assert validate_order(_valid(quantity=None))


def test_validate_quantity_rejects_bool_and_float():
    assert validate_order(_valid(quantity=True))
    assert validate_order(_valid(quantity=5.0))


def test_validate_region_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_valid(region=region)) == []
    assert validate_order(_valid(region="na"))
    assert validate_order(_valid(region="US"))
    assert validate_order(_valid(region=None))


def test_validate_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_valid(priority=priority)) == []
    assert validate_order(_valid(priority=3))
    assert validate_order(_valid(priority=-1))
    assert validate_order(_valid(priority=None))
    assert validate_order(_valid(priority=True))


def test_validate_reports_every_error():
    errors = validate_order(_valid(sku="x", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_database():
    """Cross-check against the real CHECK constraints in db/schema.sql.

    Only cases where the app and the schema agree are included; float and
    bool quantities/priorities are deliberately rejected by the app even
    though SQLite would coerce them, and are covered above.
    """
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())

    def db_accepts(order):
        try:
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
            conn.execute("DELETE FROM orders")
            return True
        except sqlite3.IntegrityError:
            return False

    skus = [None, "", "ABCDE", "ABCDEF", "A" * 16, "A" * 17]
    quantities = [None, 0, 1, 50, 250, 251]
    regions = [None, "", "NA", "EU", "APAC", "LATAM", "na", "US"]
    priorities = [None, -1, 0, 1, 2, 3]
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _valid(sku=sku, quantity=quantity, region=region, priority=priority)
                    assert (validate_order(order) == []) == db_accepts(order), order
    conn.close()
