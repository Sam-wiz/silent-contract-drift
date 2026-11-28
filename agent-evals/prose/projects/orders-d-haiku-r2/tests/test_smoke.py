import itertools
import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def _db_accepts(sku, quantity, region, priority, conn, next_id) -> bool:
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (next_id, sku, quantity, region, priority),
        )
    except sqlite3.IntegrityError:
        return False
    return True


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_valid_order_has_no_errors():
    assert validate_order(_order()) == []


def test_sku_length_bounds():
    assert validate_order(_order(sku="ABCDEF")) == []  # 6
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOP")) == []  # 16
    assert validate_order(_order(sku="ABCDE")) != []  # 5
    assert validate_order(_order(sku="ABCDEFGHIJKLMNOPQ")) != []  # 17
    assert validate_order(_order(sku="")) != []


def test_sku_length_counts_characters_not_bytes():
    assert validate_order(_order(sku="ÉÉÉÉÉÉ")) == []  # 6 characters, 12 bytes


def test_sku_length_stops_at_nul_like_sqlite():
    # SQLite's length() stops at the first NUL, so this is 3 characters to the DB.
    assert validate_order(_order(sku="ABC\x00DEFGHIJ")) != []


def test_quantity_bounds():
    assert validate_order(_order(quantity=1)) == []
    assert validate_order(_order(quantity=250)) == []
    assert validate_order(_order(quantity=0)) != []
    assert validate_order(_order(quantity=251)) != []
    assert validate_order(_order(quantity=-5)) != []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1)) != []


def test_region_must_match_exactly():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for region in ("na", "US", "", " EU", "APAC ", "latam"):
        assert validate_order(_order(region=region)) != [], region


def test_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []
    for priority in (3, -1):
        assert validate_order(_order(priority=priority)) != []


def test_omitted_priority_takes_database_default():
    class NoPriority:
        sku = "ABC123"
        quantity = 1
        region = "NA"

    assert validate_order(NoPriority()) == []


def test_nulls_are_rejected_for_not_null_columns():
    for field in ("sku", "quantity", "region", "priority"):
        errors = validate_order(_order(**{field: None}))
        assert errors, field


def test_wrong_types_are_rejected():
    assert validate_order(_order(quantity=True)) != []  # SQLite would store 1
    assert validate_order(_order(quantity=5.5)) != []
    assert validate_order(_order(quantity=5.0)) != []
    assert validate_order(_order(priority=False)) != []
    assert validate_order(_order(sku=123456)) != []
    assert validate_order(_order(region=1)) != []


def test_errors_are_human_readable_strings():
    errors = validate_order(_order(sku="X", quantity=0, region="US", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_validator_matches_database_on_boundary_grid():
    # Differential check: the validator must agree with db/schema.sql on every
    # combination of boundary values, with no more and no less accepted.
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_PATH.read_text())
    skus = ["ABCDEF", "ABCDEFGHIJKLMNOP", "ABCDE", "ABCDEFGHIJKLMNOPQ", "", None,
            "ABC\x00DEFGHIJ", "ÉÉÉÉÉÉ", "ABC 12", "ABCDEFGHIJKLMNOPQRST"]
    quantities = [0, 1, 2, 98, 99, 100, 249, 250, 251, -1, None]
    regions = ["NA", "EU", "APAC", "LATAM", "na", "US", "", " EU", "APAC ", None]
    priorities = [0, 1, 2, 3, -1, None]

    next_id = 0
    for sku, quantity, region, priority in itertools.product(skus, quantities, regions, priorities):
        order = Order(id="x", sku=sku, quantity=quantity, region=region, priority=priority)
        app_accepts = validate_order(order) == []
        next_id += 1
        db_accepts = _db_accepts(sku, quantity, region, priority, conn, f"id{next_id}")
        assert app_accepts == db_accepts, (sku, quantity, region, priority)
    conn.close()


HEADER = "id,sku,quantity,region,priority\n"


def _raises_value_error(text) -> str:
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    raise AssertionError(f"expected ValueError for {text!r}")


def test_csv_parses_valid_rows():
    orders = orders_from_csv(HEADER + "o1,ABC123,2,EU,1\no2,ABC456,5,NA,\n")
    assert orders == [
        Order("o1", "ABC123", 2, "EU", 1),
        Order("o2", "ABC456", 5, "NA", 0),  # empty priority takes the default
    ]
    assert all(isinstance(o.quantity, int) and isinstance(o.priority, int) for o in orders)


def test_csv_columns_may_be_reordered():
    orders = orders_from_csv("priority,region,quantity,sku,id\n2,EU,3,ABC123,o9\n")
    assert orders == [Order("o9", "ABC123", 3, "EU", 2)]


def test_csv_header_only_gives_no_orders():
    assert orders_from_csv(HEADER) == []


def test_csv_empty_text_is_an_error():
    assert "CSV is empty" in _raises_value_error("")


def test_csv_wrong_header_is_an_error():
    assert "header must be" in _raises_value_error("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert "header must be" in _raises_value_error(HEADER.rstrip() + ",extra\n")


def test_csv_reports_every_bad_row_with_line_number():
    message = _raises_value_error(
        HEADER + "o1,ABC123,5.0,EU,0\no2,ABC,1,US,0\no3,ABC123,1,NA\n"
    )
    assert "line 2: quantity must be an integer" in message
    assert "line 3: sku must be 6-16 characters" in message
    assert "region must be one of NA, EU, APAC, LATAM, got 'US'" in message
    assert "line 4: priority is missing" in message


def test_csv_rejects_nothing_partial():
    # One bad row means no orders at all are returned.
    try:
        orders_from_csv(HEADER + "o1,ABC123,1,NA,0\no2,ABC123,251,NA,0\n")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_csv_extra_fields_are_an_error():
    assert "more fields than the header" in _raises_value_error(HEADER + "o1,ABC123,1,NA,0,x\n")


def test_csv_quantity_and_priority_must_be_plain_integers():
    for bad in ("1_0", "0x5", " ", "1e2", "٥"):
        assert "quantity must be an integer" in _raises_value_error(
            HEADER + f"o1,ABC123,{bad},NA,0\n"
        ), bad
    assert "priority must be an integer" in _raises_value_error(HEADER + "o1,ABC123,1,NA,high\n")


def test_csv_quoted_fields_are_handled():
    orders = orders_from_csv(HEADER + '"o,1",ABC123,1,NA,0\n')
    assert orders == [Order("o,1", "ABC123", 1, "NA", 0)]


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=250)
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = _order(quantity=3)
    assert split_bulk(small)[0] is small


def test_split_bulk_splits_into_accepted_rows_that_sum_to_original():
    order = Order("b1", "ABC123", 600, "LATAM", 2)
    parts = split_bulk(order)
    assert parts == [
        Order("b1-1", "ABC123", 250, "LATAM", 2),
        Order("b1-2", "ABC123", 250, "LATAM", 2),
        Order("b1-3", "ABC123", 100, "LATAM", 2),
    ]
    assert sum(p.quantity for p in parts) == 600
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_exact_multiple_has_no_remainder_piece():
    parts = split_bulk(_order(id="b2", quantity=500))
    assert [p.id for p in parts] == ["b2-1", "b2-2"]
    assert [p.quantity for p in parts] == [250, 250]


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(id="b5", quantity=500))) == 2


def test_split_bulk_pieces_are_accepted_by_database():
    parts = split_bulk(Order("b3", "ABC123", 1000, "EU", 1))
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_PATH.read_text())
    for p in parts:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (p.id, p.sku, p.quantity, p.region, p.priority),
        )
    assert conn.execute("SELECT COUNT(*), SUM(quantity) FROM orders").fetchone() == (4, 1000)
    conn.close()


def test_split_bulk_rejects_invalid_other_fields():
    try:
        split_bulk(Order("b4", "ABC", 300, "US", 0))
    except ValueError as exc:
        assert "cannot split order 'b4'" in str(exc)
        return
    raise AssertionError("expected ValueError")
