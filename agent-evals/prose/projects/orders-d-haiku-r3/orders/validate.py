"""App-side order validation. Must accept exactly what db/schema.sql accepts.

SQLite applies each column's type affinity before it evaluates the CHECK
constraints, so a value that is not a text or integer in Python can still be
accepted (for example "5" for quantity, or 1.5, which is within 1..99). To
match that, each value is first stored into a scratch column of the same
declared type, and the checks run on what SQLite kept. The bounds below are
copied from db/schema.sql; tests/test_smoke.py cross-checks this module
against the real schema in an in-memory SQLite database.

`id` has no constraint in the schema (SQLite even accepts NULL there), so it
is not checked.
"""
import sqlite3
from dataclasses import replace

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)

_UNSTORABLE = object()


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into several orders.

    Each part carries at most max_quantity() units, with ids suffixed "-1", "-2", ...
    and the remainder in the last part. An order that already fits (or whose
    quantity is not an int) is returned unchanged as a one-item list. The input
    order is never modified.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= limit:
        return [order]
    parts = []
    remaining = quantity
    while remaining > 0:
        part_quantity = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{len(parts) + 1}", quantity=part_quantity))
        remaining -= part_quantity
    return parts


def validate_order(order) -> list:
    """Return a list of human-readable errors. An empty list means valid."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE text_col (v TEXT)")
        conn.execute("CREATE TABLE int_col (v INTEGER)")
        errors = []
        errors += _check_sku(conn, getattr(order, "sku", None))
        errors += _check_quantity(conn, getattr(order, "quantity", None))
        errors += _check_region(conn, getattr(order, "region", None))
        errors += _check_priority(conn, getattr(order, "priority", None))
        return errors
    finally:
        conn.close()


def _store(conn, table, value):
    """Store value in a column with the schema's affinity; return what SQLite kept.

    Returns (stored, length_of_stored) or _UNSTORABLE if sqlite3 cannot bind the
    value at all (such a value could never be inserted either).
    """
    try:
        conn.execute(f"DELETE FROM {table}")
        conn.execute(f"INSERT INTO {table} (v) VALUES (?)", (value,))
        return conn.execute(f"SELECT v, length(v) FROM {table}").fetchone()
    except (sqlite3.Error, OverflowError):
        return _UNSTORABLE


def _check_sku(conn, value):
    row = _store(conn, "text_col", value)
    if row is _UNSTORABLE:
        return [f"sku must be text of {SKU_MIN_LEN} to {SKU_MAX_LEN} characters"]
    stored, length = row
    if stored is None:
        return ["sku is required"]
    if not SKU_MIN_LEN <= length <= SKU_MAX_LEN:
        return [f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters long (got {length})"]
    return []


def _check_quantity(conn, value):
    row = _store(conn, "int_col", value)
    if row is _UNSTORABLE:
        return [f"quantity must be a number from {QUANTITY_MIN} to {QUANTITY_MAX}"]
    stored = row[0]
    if stored is None:
        if value is None:
            return ["quantity is required"]
        return [f"quantity must be a number from {QUANTITY_MIN} to {QUANTITY_MAX} (got {value!r})"]
    if isinstance(stored, (int, float)) and QUANTITY_MIN <= stored <= QUANTITY_MAX:
        return []
    return [f"quantity must be a number from {QUANTITY_MIN} to {QUANTITY_MAX} (got {value!r})"]


def _check_region(conn, value):
    row = _store(conn, "text_col", value)
    if row is _UNSTORABLE:
        return [f"region must be one of {', '.join(REGIONS)}"]
    stored = row[0]
    if stored is None:
        return ["region is required"]
    if stored in REGIONS:
        return []
    return [f"region must be one of {', '.join(REGIONS)} (got {value!r})"]


def _check_priority(conn, value):
    row = _store(conn, "int_col", value)
    if row is _UNSTORABLE:
        return [f"priority must be one of {', '.join(map(str, PRIORITIES))}"]
    stored = row[0]
    if stored is None:
        if value is None:
            return ["priority is required"]
        return [f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {value!r})"]
    if isinstance(stored, (int, float)) and stored in PRIORITIES:
        return []
    return [f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {value!r})"]
