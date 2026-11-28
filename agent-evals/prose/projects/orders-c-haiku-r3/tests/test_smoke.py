import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(order):
    """True if the real schema in db/schema.sql accepts this order's values."""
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


def test_order_repr_and_str():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_orders_from_csv_parses_rows():
    text = (
        "id,sku,quantity,region,priority\r\n"
        "o1,ABC123,4,EU,2\r\n"
        "o2,ABCDEF,1,NA,\r\n"
    )
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_rejects_bad_input():
    header = "id,sku,quantity,region,priority\n"
    bad_inputs = [
        "",
        "id,sku,quantity,region\no1,ABC123,1,NA\n",
        "sku,id,quantity,region,priority\nABC123,o1,1,NA,0\n",
        header + "o1,ABC123,,NA,0\n",
        header + "o1,ABC123,five,NA,0\n",
        header + "o1,ABC123,1,NA,high\n",
        header + "o1,ABC123,1,NA,0,extra\n",
    ]
    for text in bad_inputs:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")


def test_valid_order_has_no_errors():
    assert validate_order(_order()) == []
    assert validate_order(_order(sku="ABCDEFGHIJKL", quantity=99, region="APAC", priority=2)) == []


def test_sku_length_boundaries():
    assert validate_order(_order(sku="A" * 5)) != []
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 12)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 17)) != []
    assert validate_order(_order(sku="")) != []


def test_max_quantity_matches_schema_limit():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []
    assert _db_accepts(_order(quantity=max_quantity())) is True
    assert _db_accepts(_order(quantity=max_quantity() + 1)) is False


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(order)[0] is order
    assert split_bulk(_order(quantity=1)) == [_order(quantity=1)]
    # Not an integer: left for validate_order to report, not split.
    odd = _order(quantity="600")
    assert split_bulk(odd) == [odd]


def test_split_bulk_splits_over_limit_into_accepted_orders():
    pieces = split_bulk(_order(id="o1", quantity=600))
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert [p.id for p in pieces] == ["o1-1", "o1-2", "o1-3"]
    assert sum(p.quantity for p in pieces) == 600
    for piece in pieces:
        assert validate_order(piece) == []
        assert _db_accepts(piece) is True
    assert [p.quantity for p in split_bulk(_order(quantity=251))] == [250, 1]
    assert [p.quantity for p in split_bulk(_order(quantity=500))] == [250, 250]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2


def test_split_bulk_refuses_when_other_fields_are_invalid():
    try:
        split_bulk(_order(quantity=600, region="XX"))
    except ValueError as exc:
        assert "region" in str(exc)
    else:
        raise AssertionError("expected ValueError for invalid region")


def test_sku_nul_byte_counts_like_sqlite():
    # SQLite's length() stops at the first NUL: this is 3 characters to the DB.
    sku = "ABC\x00DEFGHIJ"
    assert validate_order(_order(sku=sku)) != []
    assert _db_accepts(_order(sku=sku)) is False


def test_quantity_boundaries():
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=99)) == []
    assert validate_order(_order(quantity=100)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-5)) != []


def test_region_must_match_exactly():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "Eu", "latam", "US", "", "APAC "):
        assert validate_order(_order(region=region)) != []


def test_priority_must_be_0_1_or_2():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3, 10):
        assert validate_order(_order(priority=priority)) != []


def test_missing_values_are_reported():
    for field in ("sku", "quantity", "region", "priority"):
        errors = validate_order(_order(**{field: None}))
        assert errors == [f"{field} is required"], (field, errors)


def test_wrong_python_types_are_reported():
    assert validate_order(_order(quantity="5")) != []
    assert validate_order(_order(priority="0")) != []
    assert validate_order(_order(sku=123456)) != []
    assert validate_order(_order(region=1)) != []
    # Booleans are rejected even though SQLite would store True as 1.
    assert validate_order(_order(quantity=True)) != []
    assert validate_order(_order(priority=False)) != []


def test_all_errors_are_reported_together():
    errors = validate_order(_order(sku="X", quantity=0, region="XX", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_matches_database_on_declared_types():
    # Compare the validator with the real schema over a grid of in-type values.
    skus = ["", "A" * 5, "A" * 6, "A" * 16, "A" * 17, "ABC\x00DEFGHIJ", None]
    quantities = [0, 1, 50, 250, 251, -1, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", "", None]
    priorities = [-1, 0, 1, 2, 3, None]
    checked = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    order = _order(sku=sku, quantity=quantity, region=region, priority=priority)
                    app_ok = validate_order(order) == []
                    assert app_ok == _db_accepts(order), (
                        f"mismatch for {order}: app={app_ok}, db={not app_ok}"
                    )
                    checked += 1
    assert checked == len(skus) * len(quantities) * len(regions) * len(priorities)
