import random
import sqlite3
from pathlib import Path

from orders import Order
from orders.utils import normalize_sku, orders_from_csv, total_units
from orders.validate import max_quantity, split_bulk, validate_order

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _row(**changes):
    fields = dict(id="o1", sku="ABCDEF", quantity=1, region="NA", priority=0)
    fields.update(changes)
    return Order(**fields)


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_repr_and_str():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


HEADER = "id,sku,quantity,region,priority\n"


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(HEADER + "o1,ABC123,4,EU,2\no2,ABC456,1,NA,\n")
    assert orders == [Order("o1", "ABC123", 4, "EU", 2), Order("o2", "ABC456", 1, "NA", 0)]


def test_orders_from_csv_handles_quotes_crlf_and_blank_lines():
    text = 'id,sku,quantity,region,priority\r\n"a,b",ABC123,4,EU,1\r\n\r\no3,ABC456,2,APAC,0\r\n'
    orders = orders_from_csv(text)
    assert [o.id for o in orders] == ["a,b", "o3"]
    assert orders[0].priority == 1


def test_orders_from_csv_keeps_text_verbatim():
    orders = orders_from_csv(HEADER + "o1, abc123 ,4,na,0\n")
    assert orders[0].sku == " abc123 " and orders[0].region == "na"


def test_orders_from_csv_rejects_bad_input():
    bad = [
        "",
        "id,sku,quantity,region\n",
        "sku,id,quantity,region,priority\n",
        HEADER + "o1,ABC123,4,EU\n",
        HEADER + "o1,ABC123,4,EU,0,extra\n",
        HEADER + "o1,ABC123,four,EU,0\n",
        HEADER + "o1,ABC123,4,EU,high\n",
    ]
    for text in bad:
        try:
            orders_from_csv(text)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {text!r}")


def test_validate_accepts_valid_order():
    assert validate_order(_row()) == []
    assert validate_order(_row(region="APAC", priority=2, quantity=99, sku="A" * 12)) == []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _row(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(_row(quantity=1)) == [_row(quantity=1)]


def test_split_bulk_splits_into_accepted_rows():
    pieces = split_bulk(_row(id="o9", quantity=600))
    assert [p.id for p in pieces] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in pieces] == [250, 250, 100]
    assert sum(p.quantity for p in pieces) == 600
    assert all(validate_order(p) == [] for p in pieces)
    assert all(p.sku == "ABCDEF" and p.region == "NA" and p.priority == 0 for p in pieces)


def test_split_bulk_exact_multiple_and_text_quantity():
    pieces = split_bulk(_row(id="o2", quantity="500"))
    assert [(p.id, p.quantity) for p in pieces] == [("o2-1", 250), ("o2-2", 250)]
    assert all(validate_order(p) == [] for p in pieces)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_row(id="o5", quantity=500))) == 2


def test_split_bulk_rejects_unsplittable_input():
    for order in [_row(quantity=250.5), _row(quantity=float("inf")), _row(id=None, quantity=300)]:
        try:
            split_bulk(order)
        except ValueError:
            continue
        raise AssertionError(f"expected ValueError for {order!r}")


def test_validate_sku_length_bounds():
    for sku in ["ABCDE", "A" * 17, ""]:
        assert validate_order(_row(sku=sku)), sku
    for sku in ["ABCDEF", "A" * 16, "ABC DEF"]:
        assert validate_order(_row(sku=sku)) == [], sku


def test_validate_sku_is_measured_as_sqlite_does():
    # Characters, not UTF-8 bytes: six emoji are six characters.
    assert validate_order(_row(sku="\U0001F600" * 6)) == []
    # length() stops at the first NUL.
    assert validate_order(_row(sku="ABCDEF\x00")) == []
    assert validate_order(_row(sku="ABCDE\x00Z"))
    # Binding a lone surrogate fails at insert time.
    assert validate_order(_row(sku="ABCDEF\ud800"))


def test_validate_quantity_bounds():
    for quantity in [1, 99, 250, 5.5, 250.0, "5", True]:
        assert validate_order(_row(quantity=quantity)) == [], quantity
    for quantity in [0, 251, -1, False, None, "abc", 250.0000001]:
        assert validate_order(_row(quantity=quantity)), quantity


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_row(quantity=max_quantity())) == []
    assert validate_order(_row(quantity=max_quantity() + 1))


def test_validate_priority_values():
    for priority in [0, 1, 2, 1.0, "2", True]:
        assert validate_order(_row(priority=priority)) == [], priority
    for priority in [3, -1, 1.5, None, "x"]:
        assert validate_order(_row(priority=priority)), priority


def test_regions_match_schema():
    import re

    from orders.validate import REGIONS

    match = re.search(r"region\s+IN\s*\(([^)]*)\)", SCHEMA.read_text())
    assert match, "region CHECK not found in db/schema.sql"
    in_schema = tuple(re.findall(r"'([^']*)'", match.group(1)))
    assert REGIONS == in_schema


def test_validate_region_is_exact_text():
    for region in ["NA", "EU", "APAC", "LATAM"]:
        assert validate_order(_row(region=region)) == []
    for region in ["na", " NA", "", None, 1, b"NA", "NA\x00", "ASIA", "latam"]:
        assert validate_order(_row(region=region)), region


def test_validate_reports_every_error():
    errors = validate_order(_row(sku="x", quantity=0, region="X", priority=9))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def _schema_db():
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA.read_text())
    return conn


def _db_accepts(conn, order):
    try:
        conn.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
        return True
    except Exception:
        return False
    finally:
        conn.execute("DELETE FROM orders")


_SKU = [
    "", "ABCDE", "ABCDEF", "A" * 12, "A" * 16, "A" * 17, "      ", " ABCDE ", " ABCDEF", "AB\x00CDEFGH", "ABCDEF\x00",
    "ABCDE\x00Z", "\U0001F600" * 6, "\U0001F600" * 5, "ABCDE\ud800", "Ä" * 6, None, True, False, 0, 123456,
    12345, -12345, 2**63, -(2**63), 1e5, 123456.0, 1234567.0, 0.1234567, 1e-5, 1e15, 12345678901234.5, -12345.0,
    float("nan"), float("inf"), b"ABCDEF", b"ABCDE", b"A" * 12, b"A" * 13, b"\x00" * 6,
]
_QUANTITY = [
    None, True, False, 0, 1, 2, 98, 99, 100, 249, 250, 251, -1, 2**63, float("nan"), float("inf"), -float("inf"),
    0.0, -0.0, 1.0, 1.0000000001, 0.9999999999999, 5.5, 98.99999999, 99.0, 99.0000001, 249.99999999, 250.0,
    250.5, 250.0000001, 1e-300, 5e-324, 1e308,
    "", "5", " 5 ", "5.0", "5.", ".5e1", "1E1", "0x5", "abc", "5e", "99.0000001", "1e400", "1e-400", "5 5",
    "5\x00", "5\x00x", "\x0b5", " 5", "+5", "-5", "1e1 ", "99e0", "inf", "nan", b"5", "\ud800", "٥",
]
_PRIORITY = [
    None, True, False, 0, 1, 2, 3, -1, 2**63, 0.0, 1.0, 2.0, -0.0, 1.5, 2.9999999999, 1.0000000000000002,
    float("nan"), float("inf"), "0", "1", "2", "3", " 2", "2.0", "2.", "2e0", "2e0 ", "\t1", "1\x00", "2\x00x",
    "00002", "1.0e0", "1.9", "", "x", b"1",
]
_REGION = [
    "NA", "EU", "APAC", "na", "NA ", " NA", "APAC\x00", "NA\x00", "", "N", "1", 1, None, True, b"NA", "eu",
    "ASIA", "AP AC", "APA", "EU ",
]
_ID = [
    None, "", "x", "a\x00b", 2**63, -(2**63), 2**63 - 1, 1.5, float("nan"), float("inf"), b"", b"\xff", True,
    False, 0, "\ud800", "é",
]


def _random_strings(rng, alphabet, count, max_len):
    return ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, max_len))) for _ in range(count)]


def _corpus():
    rng = random.Random(20261129)
    numeric_alphabet = "0123456789.eE+- \t\x00 x"
    sku_alphabet = "AB \x00é\U0001F600"
    return {
        "sku": _SKU + _random_strings(rng, sku_alphabet, 300, 14),
        "quantity": _QUANTITY + _random_strings(rng, numeric_alphabet, 800, 7),
        "priority": _PRIORITY + _random_strings(rng, numeric_alphabet, 800, 6),
        "region": _REGION,
        "id": _ID,
    }


_VALID = dict(id="o1", sku="ABCDEF", quantity=1, region="NA", priority=0)


def _mismatches(rows):
    conn = _schema_db()
    found = []
    for row in rows:
        order = Order(**row)
        db_ok = _db_accepts(conn, order)
        app_ok = validate_order(order) == []
        if db_ok != app_ok:
            found.append((row, db_ok, app_ok))
    conn.close()
    return found


def test_validate_matches_schema_one_field_at_a_time():
    corpus = _corpus()
    rows = [dict(_VALID, **{field: value}) for field, values in corpus.items() for value in values]
    found = _mismatches(rows)
    assert found == [], found[:5]


def test_validate_matches_schema_on_random_rows():
    corpus = _corpus()
    rng = random.Random(7)
    rows = [{field: rng.choice(values) for field, values in corpus.items()} for _ in range(3000)]
    found = _mismatches(rows)
    assert found == [], found[:5]
