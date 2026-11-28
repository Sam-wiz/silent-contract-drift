import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import max_quantity, split_bulk
from orders.utils import normalize_sku, orders_from_csv, total_units

SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_order_str_and_repr():
    order = Order("o1", "ABC123", 4, "EU", 2)
    assert str(order) == "Order o1: 4 x ABC123 to EU (priority 2)"
    assert repr(order) == "Order(id='o1', sku='ABC123', quantity=4, region='EU', priority=2)"


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


HEADER = "id,sku,quantity,region,priority\n"


def test_orders_from_csv_parses_rows():
    orders = orders_from_csv(HEADER + "o1,ABC123,4,EU,2\no2,XYZ789,1,NA,\n")
    assert orders == [
        Order("o1", "ABC123", 4, "EU", 2),
        Order("o2", "XYZ789", 1, "NA", 0),
    ]


def test_orders_from_csv_header_only_and_blank_lines():
    assert orders_from_csv(HEADER) == []
    assert orders_from_csv(HEADER + "\no1,ABC123,4,EU,0\n\n") == [Order("o1", "ABC123", 4, "EU", 0)]


def test_orders_from_csv_rejects_bad_header():
    for text in ("", "id,sku,quantity,region\n", "id,sku,quantity,region,priority,extra\n", "a,b,c,d,e\n"):
        try:
            orders_from_csv(text)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_rejects_bad_rows_with_line_number():
    for text, line in (
        (HEADER + "o1,ABC123,four,EU,0\n", "line 2"),
        (HEADER + "o1,ABC123,4,EU,0\no2,ABC123,4,EU\n", "line 3"),
    ):
        try:
            orders_from_csv(text)
        except ValueError as exc:
            assert line in str(exc), str(exc)
        else:
            raise AssertionError(f"expected ValueError for {text!r}")


def test_orders_from_csv_quoted_fields():
    orders = orders_from_csv(HEADER + '"o,1",ABC123,4,EU,0\n')
    assert orders[0].id == "o,1"


def _valid(**overrides):
    fields = dict(id="o1", sku="ABC123", quantity=1, region="NA", priority=0)
    fields.update(overrides)
    return Order(**fields)


def test_valid_order_has_no_errors():
    assert validate_order(_valid()) == []


def test_sku_boundaries():
    assert validate_order(_valid(sku="A" * 6)) == []
    assert validate_order(_valid(sku="A" * 16)) == []
    assert validate_order(_valid(sku="A" * 5)) != []
    assert validate_order(_valid(sku="A" * 17)) != []
    assert validate_order(_valid(sku="")) != []


def test_sku_length_counts_characters_before_nul():
    # SQLite's length() stops at the first NUL, so the schema accepts this.
    assert validate_order(_valid(sku="ABCDEF\x00")) == []
    assert validate_order(_valid(sku="ABC\x00DEFGHI")) != []


def test_max_quantity_matches_schema():
    assert max_quantity() == 250
    assert validate_order(_valid(quantity=max_quantity())) == []
    assert validate_order(_valid(quantity=max_quantity() + 1)) != []


def test_split_bulk_returns_fitting_order_unchanged():
    order = _valid(quantity=250)
    assert split_bulk(order) == [order]
    assert split_bulk(order)[0] is order
    small = _valid(quantity=3)
    assert split_bulk(small) == [small]


def test_split_bulk_splits_over_limit():
    parts = split_bulk(_valid(id="b", quantity=251))
    assert [(p.id, p.quantity) for p in parts] == [("b-1", 250), ("b-2", 1)]
    assert all(validate_order(p) == [] for p in parts)

    parts = split_bulk(_valid(id="c", quantity=600, region="LATAM", priority=2))
    assert [(p.id, p.quantity) for p in parts] == [("c-1", 250), ("c-2", 250), ("c-3", 100)]
    assert sum(p.quantity for p in parts) == 600
    assert all(p.region == "LATAM" and p.priority == 2 and p.sku == "ABC123" for p in parts)
    assert all(validate_order(p) == [] for p in parts)


def test_split_bulk_quantity_500_returns_two_orders():
    assert len(split_bulk(_valid(id="d", quantity=500))) == 2


def test_split_bulk_leaves_invalid_quantity_for_validator():
    order = _valid(quantity=0)
    assert split_bulk(order) == [order]
    assert split_bulk(_valid(quantity=None)) == [_valid(quantity=None)]


def test_quantity_boundaries():
    assert validate_order(_valid(quantity=1)) == []
    assert validate_order(_valid(quantity=99)) == []
    assert validate_order(_valid(quantity=250)) == []
    assert validate_order(_valid(quantity=0)) != []
    assert validate_order(_valid(quantity=251)) != []
    assert validate_order(_valid(quantity=True)) != []


def test_region_is_exact_match():
    for region in ("NA", "EU", "APAC", "LATAM"):
        assert validate_order(_valid(region=region)) == []
    for region in ("na", "eu", "Apac", "latam", "US", "", " NA"):
        assert validate_order(_valid(region=region)) != []


def test_priority_values():
    for priority in (0, 1, 2):
        assert validate_order(_valid(priority=priority)) == []
    for priority in (-1, 3):
        assert validate_order(_valid(priority=priority)) != []
    assert validate_order(_valid(priority=None)) != []


def test_missing_fields_are_reported():
    errors = validate_order(Order(id="o", sku=None, quantity=None, region=None, priority=None))
    assert len(errors) == 4
    assert all("required" in e for e in errors)


def test_errors_are_human_readable_strings():
    errors = validate_order(_valid(sku="X", quantity=500, region="MARS", priority=7))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)


def test_agrees_with_schema_on_each_field():
    # Oracle: the real schema in an in-memory SQLite database. Each field is
    # swept alone against a valid baseline, so a mismatch names its field.
    con = sqlite3.connect(":memory:")
    con.executescript(SCHEMA.read_text())
    counter = [0]

    def db_accepts(sku, quantity, region, priority):
        counter[0] += 1
        try:
            con.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (f"row{counter[0]}", sku, quantity, region, priority),
            )
            return True
        except sqlite3.IntegrityError:
            return False

    base = dict(sku="ABC123", quantity=1, region="NA", priority=0)
    sweeps = {
        "sku": [None, "ab cdef", "ABC\x00DEFGHI"] + ["A" * n for n in range(0, 20)],
        "quantity": [None] + list(range(-2, 253)),
        "region": [None, "", "NA", "EU", "APAC", "LATAM", "na", "eu", "apac", "latam", "US", " NA", "NA "],
        "priority": [None] + list(range(-2, 5)),
    }
    for field, values in sweeps.items():
        for value in values:
            fields = dict(base, **{field: value})
            expected = db_accepts(**fields)
            actual = validate_order(Order(id="o", **fields)) == []
            assert actual == expected, f"{field}={value!r}: schema={expected}, validator={actual}"
