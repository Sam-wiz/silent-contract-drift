import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 2, "EU", 1)
    assert str(order) == "Order o1: 2 x ABC123 to EU (priority 1)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=2, region='EU', priority=1)"


def test_orders_from_csv_parses_rows():
    text = "id,sku,quantity,region,priority\no1,ABC123,2,EU,1\no2,DEF456,5,NA,\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "DEF456", 5, "NA", 0),
    ]


def test_orders_from_csv_empty_input():
    assert orders_from_csv("") == []
    assert orders_from_csv("id,sku,quantity,region,priority\n") == []


def test_orders_from_csv_missing_column_raises():
    try:
        orders_from_csv("id,sku,quantity,region\no1,ABC123,2,EU\n")
    except ValueError as exc:
        assert "priority" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_orders_from_csv_bad_integer_names_line():
    try:
        orders_from_csv("id,sku,quantity,region,priority\no1,ABC123,two,EU,0\n")
    except ValueError as exc:
        assert "line 2" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_valid_order_has_no_errors():
    assert validate_order(_order()) == []


def test_sku_length_boundaries():
    assert validate_order(_order(sku="A" * 6)) == []
    assert validate_order(_order(sku="A" * 16)) == []
    assert validate_order(_order(sku="A" * 5)) != []
    assert validate_order(_order(sku="A" * 17)) != []


def test_sku_length_counts_characters_not_bytes():
    # Six code points, far more than six UTF-8 bytes; SQLite length() counts characters.
    assert validate_order(_order(sku="\U0001F600" * 6)) == []


def test_sku_embedded_nul_truncates_length_like_sqlite():
    # SQLite length() stops at the first NUL, so this is 3 long to the database.
    assert validate_order(_order(sku="ABC\x00DEFGH")) != []


def test_quantity_boundaries():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=251)) != []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", " NA", "NA ", "US", "latam", ""):
        assert validate_order(_order(region=region)) != []


def test_priority_allowed_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_order(priority=priority)) != []


def test_null_fields_are_rejected():
    for field in ("sku", "quantity", "region", "priority"):
        assert validate_order(_order(**{field: None})) != [], field


def test_non_integer_quantity_and_priority_are_rejected():
    # The model declares int; bool and float are not accepted even where
    # SQLite would coerce them.
    for value in (True, 5.0, 5.5, "5"):
        assert validate_order(_order(quantity=value)) != [], repr(value)
    for value in (True, 1.0, "1"):
        assert validate_order(_order(priority=value)) != [], repr(value)


def test_error_messages_are_readable():
    errors = validate_order(_order(sku="ABC", quantity=0, region="XX", priority=7))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    assert any("sku" in e for e in errors)
    assert any("quantity" in e for e in errors)
    assert any("region" in e for e in errors)
    assert any("priority" in e for e in errors)


def test_matches_database_on_constrained_values():
    # Differential check: the database schema is the oracle for values where
    # the declared types match, so type coercion does not interfere.
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    skus = ["A" * n for n in range(0, 19)] + ["ABC\x00DEFGH", "\U0001F600" * 6, "ABC\x00"]
    quantities = [-1, 0, 1, 50, 99, 250, 251]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", ""]
    priorities = [-1, 0, 1, 2, 3]
    row_id = 0
    for sku in skus:
        for quantity in quantities:
            for region in regions:
                for priority in priorities:
                    row_id += 1
                    order = Order(f"id{row_id}", sku, quantity, region, priority)
                    try:
                        conn.execute(
                            "INSERT INTO orders (id, sku, quantity, region, priority) "
                            "VALUES (?, ?, ?, ?, ?)",
                            (order.id, sku, quantity, region, priority),
                        )
                        db_ok = True
                    except sqlite3.IntegrityError:
                        db_ok = False
                    assert db_ok == (validate_order(order) == []), order


def test_split_bulk_leaves_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    result = split_bulk(order)
    assert result == [order]
    assert result[0] is order


def test_split_bulk_splits_remainder_into_last_row():
    order = _order(id="o1", quantity=max_quantity() + 1)
    parts = split_bulk(order)
    assert [p.id for p in parts] == ["o1-1", "o1-2"]
    assert [p.quantity for p in parts] == [max_quantity(), 1]


def test_split_bulk_exact_multiple_has_no_empty_row():
    parts = split_bulk(_order(id="o2", quantity=2 * max_quantity()))
    assert [p.quantity for p in parts] == [max_quantity(), max_quantity()]
    assert [p.id for p in parts] == ["o2-1", "o2-2"]


def test_split_bulk_preserves_total_and_other_fields():
    order = _order(id="o3", sku="ABCDEFGH", region="LATAM", priority=2, quantity=751)
    parts = split_bulk(order)
    assert sum(p.quantity for p in parts) == 751
    assert all(validate_order(p) == [] for p in parts)
    for p in parts:
        assert (p.sku, p.region, p.priority) == ("ABCDEFGH", "LATAM", 2)


def test_split_bulk_passes_through_non_integer_quantity():
    order = _order(quantity=None)
    assert split_bulk(order) == [order]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(quantity=500))) == 2
