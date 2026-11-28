import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_repr_is_unambiguous():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_order_str_is_readable():
    assert str(Order("o1", "ABC123", 4, "EU", 2)) == "Order o1: 4 x ABC123 to EU (priority 2)"


CSV_HEADER = "id,sku,quantity,region,priority\n"


def _raises_value_error(text):
    try:
        orders_from_csv(text)
    except ValueError as exc:
        return str(exc)
    return None


def test_orders_from_csv_parses_rows():
    text = CSV_HEADER + "o1,ABC123,4,EU,2\no2,ABCDEF,1,NA,0\n"
    assert orders_from_csv(text) == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "ABCDEF", 1, "NA", 0),
    ]


def test_orders_from_csv_empty_inputs():
    assert orders_from_csv("") == []
    assert orders_from_csv(CSV_HEADER) == []


def test_orders_from_csv_keeps_values_unnormalized():
    # Parsing does not strip or validate; that is validate_order's job.
    (order,) = orders_from_csv(CSV_HEADER + "o1,abc123 ,100,na,0\n")
    assert (order.sku, order.quantity, order.region) == ("abc123 ", 100, "na")


def test_orders_from_csv_rejects_bad_header():
    message = _raises_value_error("id,sku,quantity,region\no1,ABC123,1,NA\n")
    assert message and "header" in message


def test_orders_from_csv_rejects_short_row_with_line_number():
    message = _raises_value_error(CSV_HEADER + "o1,ABC123,1,NA,0\no2,ABC123,1,NA\n")
    assert message and "line 3" in message


def test_orders_from_csv_rejects_long_row():
    message = _raises_value_error(CSV_HEADER + "o1,ABC123,1,NA,0,extra\n")
    assert message and "line 2" in message


def test_orders_from_csv_rejects_non_integer_quantity():
    message = _raises_value_error(CSV_HEADER + "o1,ABC123,many,NA,0\n")
    assert message and "line 2" in message and "many" in message


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def _order(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_validate_accepts_valid_order():
    assert validate_order(_order()) == []


def test_validate_accepts_schema_boundaries():
    for sku in ("ABCDEF", "ABCDEFGHIJKLMNOP"):
        assert validate_order(_order(sku=sku)) == []
    for quantity in (1, 250):
        assert validate_order(_order(quantity=quantity)) == []
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_order(region=region)) == []
    for priority in (0, 1, 2):
        assert validate_order(_order(priority=priority)) == []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_order(quantity=max_quantity())) == []
    assert validate_order(_order(quantity=max_quantity() + 1))


def test_split_bulk_returns_fitting_order_unchanged():
    order = _order(quantity=max_quantity())
    result = split_bulk(order)
    assert len(result) == 1 and result[0] is order
    small = _order(quantity=1)
    assert split_bulk(small) == [small]


def test_split_bulk_splits_over_limit():
    order = _order(id="o1", quantity=max_quantity() + 1, priority=2, region="LATAM")
    pieces = split_bulk(order)
    assert [p.id for p in pieces] == ["o1-1", "o1-2"]
    assert [p.quantity for p in pieces] == [max_quantity(), 1]
    assert sum(p.quantity for p in pieces) == order.quantity
    for p in pieces:
        assert (p.sku, p.region, p.priority) == (order.sku, order.region, order.priority)
        assert validate_order(p) == []


def test_split_bulk_multiple_full_chunks():
    pieces = split_bulk(_order(id="o2", quantity=3 * max_quantity()))
    assert [p.id for p in pieces] == ["o2-1", "o2-2", "o2-3"]
    assert [p.quantity for p in pieces] == [max_quantity()] * 3


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_order(id="o5", quantity=500))) == 2


def test_split_bulk_leaves_non_integer_quantity_alone():
    order = _order(quantity=None)
    assert split_bulk(order) == [order]


def test_validate_rejects_sku_length():
    for sku in ("", "ABCDE", "ABCDEFGHIJKLMNOPQ"):
        assert any("sku" in e for e in validate_order(_order(sku=sku))), sku


def test_validate_rejects_quantity_out_of_range():
    for quantity in (0, -1, 251):
        assert any("quantity" in e for e in validate_order(_order(quantity=quantity))), quantity


def test_validate_rejects_unknown_region():
    for region in ("na", "US", "", "APAC "):
        assert any("region" in e for e in validate_order(_order(region=region))), region


def test_validate_rejects_unknown_priority():
    for priority in (-1, 3):
        assert any("priority" in e for e in validate_order(_order(priority=priority))), priority


def test_validate_rejects_null_fields():
    for field in ("sku", "quantity", "region", "priority"):
        errors = validate_order(_order(**{field: None}))
        assert any(field in e and "required" in e for e in errors), field


def test_validate_rejects_bool_quantity():
    assert validate_order(_order(quantity=True))


def test_validate_reports_every_error():
    errors = validate_order(_order(sku="X", quantity=0, region="XX", priority=9))
    assert len(errors) == 4


def test_validate_agrees_with_sqlite_schema():
    # Differential check: insert each candidate into the real schema and compare
    # the database's verdict with the validator's. Cases where SQLite's type
    # affinity coerces a value (e.g. the text '5' into an INTEGER column) are
    # excluded on purpose; see the note in orders/validate.py.
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    candidates = [
        dict(sku="ABCDEF"), dict(sku="ABCDEFGHIJKLMNOP"), dict(sku="ABCDE"),
        dict(sku="ABCDEFGHIJKLMNOPQ"), dict(sku=""), dict(sku="ÄÄÄÄÄÄ"), dict(sku=None),
        dict(quantity=1), dict(quantity=250), dict(quantity=0), dict(quantity=251),
        dict(quantity=None),
        dict(region="NA"), dict(region="EU"), dict(region="APAC"), dict(region="LATAM"),
        dict(region="na"),
        dict(region=""), dict(region=None),
        dict(priority=0), dict(priority=1), dict(priority=2), dict(priority=3),
        dict(priority=-1), dict(priority=None),
    ]
    for i, overrides in enumerate(candidates):
        fields = dict(id=f"row{i}", sku="ABC123", quantity=1, region="NA", priority=0)
        fields.update(overrides)
        order = Order(**fields)
        try:
            conn.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (fields["id"], fields["sku"], fields["quantity"], fields["region"], fields["priority"]),
            )
            db_accepts = True
        except sqlite3.IntegrityError:
            db_accepts = False
        assert db_accepts == (validate_order(order) == []), (overrides, validate_order(order))
    conn.close()
