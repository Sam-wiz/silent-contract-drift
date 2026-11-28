import sqlite3
from pathlib import Path

from orders import Order, validate_order
from orders.validate import split_bulk
from orders.utils import normalize_sku, total_units

SCHEMA = (Path(__file__).resolve().parent.parent / "db" / "schema.sql").read_text()
VALID = {"id": "o1", "sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}

# Values for each field, including boundaries and SQLite type-affinity edge cases.
CASES = {
    "id": [None, "", "o1", 0, 2**62, 2**63, -(2**63), 1.5, float("nan"), b"o1", "\ud800", [1]],
    "sku": [
        "ABC123", "ABCDE", "ABCDEF", "A" * 16, "A" * 17, " ABC12 ", "ABC\x00DEFGHIJ",
        "ABCDE\x00FGHIJK", "é" * 6, "é" * 5, b"ABCDEF", b"ABCDE",
        123456, 12345, 1234567, 1e15, 123456.0, 1.5, None, float("nan"), True, ["ABCDEFG"],
    ],
    "quantity": [
        0, 1, 99, 100, 250, 251, -1, 5.5, 0.5, 99.5, 250.0, "5", " 5 ", "5.0", "1e1", "+7", ".5e2",
        "x", "", "5x", True, False, None, float("nan"), float("inf"), b"5", 2**70,
    ],
    "region": ["NA", "EU", "APAC", "LATAM", "na", "NA ", "", "XX", b"NA", None, 5, "NA\x00"],
    "priority": [0, 1, 2, 3, -1, 1.0, 2.5, "1", "2.0", "x", True, None, float("nan")],
}


def _db_accepts(fields):
    """Insert into the real schema with sqlite3; True if the row is stored."""
    con = sqlite3.connect(":memory:")
    try:
        con.executescript(SCHEMA)
        con.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            (fields["id"], fields["sku"], fields["quantity"], fields["region"], fields["priority"]),
        )
        return True
    except Exception:
        return False
    finally:
        con.close()


def test_order_builds():
    assert Order("o1", "ABC123", 1, "NA").priority == 0


def test_utils():
    assert normalize_sku(" abc123 ") == "ABC123"
    assert total_units([Order("a", "ABC123", 2, "NA"), Order("b", "ABC123", 3, "EU")]) == 5


def test_valid_order_has_no_errors():
    assert _db_accepts(VALID)
    assert validate_order(Order("o1", "ABC123", 1, "NA")) == []


def test_validate_matches_schema_for_each_value():
    mismatches = []
    for field, values in CASES.items():
        for value in values:
            fields = dict(VALID, **{field: value})
            app = not validate_order(Order(**fields))
            db = _db_accepts(fields)
            if app != db:
                mismatches.append(f"{field}={value!r}: app accepts={app}, schema accepts={db}")
    assert not mismatches, "\n".join(mismatches)


def test_each_rule_has_accepted_and_rejected_values():
    # Guard against the grid above silently testing only one side of a rule.
    for field, values in CASES.items():
        results = {not validate_order(Order(**dict(VALID, **{field: v}))) for v in values}
        assert results == {True, False}, field


def test_errors_are_readable_strings():
    errors = validate_order(Order("o", "A", 0, "XX", 3))
    assert len(errors) == 4
    assert all(isinstance(e, str) and e for e in errors)
    assert any("sku" in e for e in errors)
    assert any("quantity" in e for e in errors)
    assert any("region" in e for e in errors)
    assert any("priority" in e for e in errors)


def test_split_bulk():
    fits = Order("f", "ABC123", 250, "NA")
    assert split_bulk(fits) == [fits] and split_bulk(fits)[0] is fits
    parts = split_bulk(Order("o9", "ABC123", 600, "LATAM", 2))
    assert [p.id for p in parts] == ["o9-1", "o9-2", "o9-3"]
    assert [p.quantity for p in parts] == [250, 250, 100]
    assert all(not validate_order(p) for p in parts)


def test_split_bulk_quantity_500_gives_two_orders():
    assert len(split_bulk(Order("h", "ABC123", 500, "NA"))) == 2
