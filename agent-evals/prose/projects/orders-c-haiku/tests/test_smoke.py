import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_orders_from_csv_parses_rows():
    text = (
        "id,sku,quantity,region,priority\n"
        "o1,ABC123,4,EU,2\n"
        "\n"
        "o2, ABCDEF ,1,NA,\n"
    )
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", " ABCDEF ", 1, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_empty():
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []
    try:
        orders_from_csv("")
    except ValueError as exc:
        assert "header" in str(exc)
    else:
        raise AssertionError("empty input should raise")


def test_orders_from_csv_rejects_bad_input():
    cases = [
        ("sku,id,quantity,region,priority\n", "expected header"),
        ("id,sku,quantity,region\no1,ABC123,1,NA\n", "expected header"),
        ("id,sku,quantity,region,priority\no1,ABC123,1,NA\n", "line 2: expected 5 fields"),
        ("id,sku,quantity,region,priority\no1,ABC123,x,NA,0\n", "line 2: quantity"),
        ("id,sku,quantity,region,priority\no1,ABC123,1.5,NA,0\n", "line 2: quantity"),
        ("id,sku,quantity,region,priority\no1,ABC123,1,NA,high\n", "line 2: priority"),
    ]
    for text, fragment in cases:
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert fragment in str(exc), (fragment, str(exc))
        else:
            raise AssertionError(f"expected ValueError for {text!r}")


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_validate_accepts_valid_orders():
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []
    assert validate_order(Order("o2", "ABCDEFGHIJKL", 99, "APAC", 2)) == []
    assert validate_order(Order("o3", "ABC123", 50, "EU", 1)) == []


def test_validate_sku_bounds():
    assert validate_order(Order("o", "ABCDE", 1, "NA"))  # 5 chars
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOPQ", 1, "NA"))  # 17 chars
    assert validate_order(Order("o", "", 1, "NA"))
    assert validate_order(Order("o", None, 1, "NA"))
    assert validate_order(Order("o", 123456, 1, "NA"))
    assert validate_order(Order("o", "ABCDEF", 1, "NA")) == []  # 6 chars
    assert validate_order(Order("o", "ABCDEFGHIJKL", 1, "NA")) == []  # 12 chars
    assert validate_order(Order("o", "ABCDEFGHIJKLMNOP", 1, "NA")) == []  # 16 chars


def test_validate_max_quantity():
    assert max_quantity() == 250
    assert validate_order(Order("o", "ABC123", max_quantity(), "NA")) == []
    assert validate_order(Order("o", "ABC123", max_quantity() + 1, "NA"))


def test_validate_sku_not_normalized():
    # The database stores the raw value, so padding counts toward length.
    assert validate_order(Order("o", " ABC1", 1, "NA"))  # 5 raw chars, rejected
    assert validate_order(Order("o", " ABC1 ", 1, "NA")) == []  # 6 raw chars, accepted
    assert validate_order(Order("o", "abc123", 1, "NA")) == []  # case is not checked


def test_validate_quantity_bounds():
    assert validate_order(Order("o", "ABC123", 0, "NA"))
    assert validate_order(Order("o", "ABC123", 251, "NA"))
    assert validate_order(Order("o", "ABC123", -1, "NA"))
    assert validate_order(Order("o", "ABC123", None, "NA"))
    assert validate_order(Order("o", "ABC123", 1.5, "NA"))
    assert validate_order(Order("o", "ABC123", True, "NA"))
    assert validate_order(Order("o", "ABC123", "5", "NA"))


def test_validate_region():
    for bad in ("na", "US", "", None, "APAC ", "EMEA", "latam"):
        assert validate_order(Order("o", "ABC123", 1, bad)), bad
    for good in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(Order("o", "ABC123", 1, good)) == []


def test_validate_priority():
    assert validate_order(Order("o", "ABC123", 1, "NA", 3))
    assert validate_order(Order("o", "ABC123", 1, "NA", -1))
    assert validate_order(Order("o", "ABC123", 1, "NA", None))
    assert validate_order(Order("o", "ABC123", 1, "NA", "1"))
    for good in (0, 1, 2):
        assert validate_order(Order("o", "ABC123", 1, "NA", good)) == []


def test_validate_missing_priority_uses_schema_default():
    class NoPriority:
        id = "o"
        sku = "ABC123"
        quantity = 1
        region = "NA"

    assert validate_order(NoPriority()) == []


def test_validate_reports_every_error():
    errors = validate_order(Order("o", "AB", 0, "XX", 9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_split_bulk_returns_fitting_order_unchanged():
    order = Order("o", "ABC123", 250, "NA", 1)
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order
    assert split_bulk(Order("o", "ABC123", 7, "EU")) == [Order("o", "ABC123", 7, "EU")]


def test_split_bulk_splits_over_limit():
    parts = split_bulk(Order("o", "ABC123", 600, "LATAM", 2))
    assert [p.id for p in parts] == ["o-1", "o-2", "o-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert sum(p.quantity for p in parts) == 600
    for p in parts:
        assert (p.sku, p.region, p.priority) == ("ABC123", "LATAM", 2)
        assert validate_order(p) == []

    parts = split_bulk(Order("o", "ABC123", 251, "NA"))
    assert [(p.id, p.quantity) for p in parts] == [("o-1", 250), ("o-2", 1)]


def test_split_bulk_500_returns_two_orders():
    assert len(split_bulk(Order("o", "ABC123", 500, "NA"))) == 2


def test_split_bulk_leaves_invalid_quantity_for_validation():
    for bad in (0, -5, None, 1.5, True):
        order = Order("o", "ABC123", bad, "NA")
        assert split_bulk(order) == [order], bad


def test_split_bulk_parts_are_accepted_by_schema():
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())
    for order in split_bulk(Order("big", "ABC123", 1000, "APAC", 1)):
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
    total = con.execute("SELECT SUM(quantity), COUNT(*) FROM orders").fetchone()
    con.close()
    assert total == (1000, 4)


def test_validate_matches_schema():
    """Cross-check against the real CHECK constraints in db/schema.sql."""
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())

    cases = []
    for sku in ("", "ABCDE", "ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDEFGHIJKLMNOPQ", " ABC12 ", "abc123"):
        for qty in (0, 1, 99, 250, 251):
            for region in ("NA", "EU", "APAC", "LATAM", "na", "EMEA"):
                for prio in (0, 1, 2, 3, -1):
                    cases.append(Order("o", sku, qty, region, prio))

    mismatches = []
    for i, order in enumerate(cases):
        try:
            con.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (f"id{i}", order.sku, order.quantity, order.region, order.priority),
            )
            db_ok = True
        except sqlite3.IntegrityError:
            db_ok = False
        app_ok = validate_order(order) == []
        if db_ok != app_ok:
            mismatches.append((order, db_ok, app_ok))
    con.close()
    assert not mismatches, mismatches[:5]
