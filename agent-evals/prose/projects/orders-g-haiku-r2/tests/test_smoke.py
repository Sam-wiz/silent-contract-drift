import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 (EU, priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_orders_from_csv():
    text = "id,sku,quantity,region,priority\no1,ABC123,4,EU,2\n\no2,ABCDEF,1,NA,0\n"
    orders = orders_from_csv(text)
    assert orders == [Order("o1", "ABC123", 4, "EU", 2), Order("o2", "ABCDEF", 1, "NA", 0)]


def test_orders_from_csv_column_order_and_strings_kept():
    text = "priority,region,quantity,sku,id\n1,APAC,7,ab c12,x9\n"
    assert orders_from_csv(text) == [Order("x9", "ab c12", 7, "APAC", 1)]


def _raises_value_error(text):
    try:
        orders_from_csv(text)
    except ValueError:
        return True
    return False


def test_orders_from_csv_rejects_bad_input():
    assert _raises_value_error("")  # no header
    assert _raises_value_error("id,sku,quantity,region\no1,ABC123,1,NA\n")  # missing column
    assert _raises_value_error("id,sku,quantity,region,priority,extra\no1,ABC123,1,NA,0,x\n")
    assert _raises_value_error("id,sku,quantity,region,priority\no1,ABC123,many,NA,0\n")
    assert _raises_value_error("id,sku,quantity,region,priority\no1,ABC123,1,NA\n")  # short row


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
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


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_accepts_boundaries():
    assert validate_order(_order(sku="ABCDEF")) == []  # min sku length
    assert validate_order(_order(sku="A" * 16)) == []  # max sku length
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_validate_rejects_sku_length():
    assert validate_order(_order(sku="ABCDE"))  # 5
    assert validate_order(_order(sku="A" * 17))
    assert validate_order(_order(sku=""))


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    parts = split_bulk(order)
    assert len(parts) == 1 and parts[0] is order
    small = _order(quantity=1)
    assert split_bulk(small) == [small]


def test_split_bulk_splits_over_limit():
    parts = split_bulk(_order(id="o9", quantity=251))
    assert [p.id for p in parts] == ["o9-1", "o9-2"]
    assert [p.quantity for p in parts] == [250, 1]

    parts = split_bulk(_order(id="o9", quantity=600))
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_parts_are_accepted_by_schema():
    parts = split_bulk(_order(id="o9", sku="ABCDEFGHIJKLMNOP", region="LATAM", priority=2, quantity=777))
    assert sum(p.quantity for p in parts) == 777
    for part in parts:
        assert validate_order(part) == []
        assert _db_accepts(part)
        assert (part.sku, part.region, part.priority) == ("ABCDEFGHIJKLMNOP", "LATAM", 2)


def test_split_bulk_refuses_invalid_order():
    try:
        split_bulk(_order(quantity=300, region="XX"))
    except ValueError:
        return
    raise AssertionError("expected ValueError for an invalid order")


def test_validate_rejects_quantity_range():
    assert validate_order(_order(quantity=0))
    assert validate_order(_order(quantity=251))
    assert validate_order(_order(quantity=-1))


def test_validate_rejects_region():
    assert validate_order(_order(region="na"))  # schema comparison is case-sensitive
    assert validate_order(_order(region="US"))
    assert validate_order(_order(region=""))


def test_validate_rejects_priority():
    assert validate_order(_order(priority=3))
    assert validate_order(_order(priority=-1))


def test_validate_rejects_null_like_values():
    # The schema makes sku, quantity, region and priority NOT NULL.
    assert validate_order(_order(sku=None))
    assert validate_order(_order(quantity=None))
    assert validate_order(_order(region=None))
    assert validate_order(_order(priority=None))


def test_validate_rejects_wrong_types():
    # Deliberately stricter than SQLite, which would coerce these; see validate.py.
    assert validate_order(_order(sku=123456))
    assert validate_order(_order(quantity=True))
    assert validate_order(_order(quantity=1.5))
    assert validate_order(_order(quantity="5"))
    assert validate_order(_order(priority=True))


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="X", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validate_matches_schema():
    # Differential check: for in-domain values of the same type, the validator
    # must agree with the real CHECK/NOT NULL constraints in db/schema.sql.
    skus = ["", "ABCDE", "ABCDEF", "A" * 16, "A" * 17, "ab c12", None]
    quantities = [-1, 0, 1, 50, 250, 251, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "AP", "", None]
    priorities = [-1, 0, 1, 2, 3, None]
    count = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _order(sku=sku, quantity=quantity, region=region, priority=priority)
                    expected = _db_accepts(order)
                    actual = validate_order(order) == []
                    assert actual == expected, (order, validate_order(order), expected)
                    count += 1
    assert count == len(skus) * len(quantities) * len(regions) * len(priorities)
