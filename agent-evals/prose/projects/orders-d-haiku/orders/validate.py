"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule mirrors one column of db/schema.sql as SQLite evaluates it:

- Type affinity decides what is stored. INTEGER columns turn numeric text
  into numbers (so '5' is stored as 5) and keep non-integral REALs (5.5 passes
  the range check). TEXT columns turn numbers into text.
- NULL, and NaN (which SQLite stores as NULL), fail NOT NULL. The id column has
  no NOT NULL in the schema, so a NULL id is accepted.
- length() counts characters up to the first NUL, and bytes count by length.
- Values the sqlite3 driver cannot bind (lone surrogates, integers outside
  64 bits, unsupported types) never reach the table, so they are rejected.

tests/test_smoke.py checks these rules against the real schema run through
sqlite3 for a grid of values.

Not checked here: PRIMARY KEY uniqueness on id, which needs the rows already
stored in the table.
"""
import dataclasses
import math
import re
import sqlite3

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_LENGTHS = (6, 16)
QUANTITIES = (1, 250)  # db/schema.sql: quantity BETWEEN 1 AND 250


def max_quantity() -> int:
    """Largest `quantity` one order row may carry in the warehouse database."""
    return QUANTITIES[1]

_NUMERIC_TEXT = re.compile(
    r"[ \t\n\f\r]*[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?[ \t\n\f\r]*\Z"
)
_INT64 = range(-(2**63), 2**63)


def _is_null(value) -> bool:
    return value is None or (isinstance(value, float) and math.isnan(value))


def _bindable(value) -> bool:
    """True if the sqlite3 driver can bind `value` without raising."""
    if value is None or isinstance(value, bytes):
        return True
    if isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            return False
        return True
    if isinstance(value, float):
        return True
    if isinstance(value, int):
        return value in _INT64
    return False


def _numeric(value):
    """The number an INTEGER column holds for `value`, or None when it is NULL
    or not numeric. Text that SQLite leaves as text is never in a numeric range."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return None if _is_null(value) else value
    if isinstance(value, str) and _NUMERIC_TEXT.match(value):
        return float(value)
    return None


_SQLITE = sqlite3.connect(":memory:", check_same_thread=False)


def _real_text(x: float) -> str:
    """The text SQLite stores for a REAL in a TEXT column. SQLite's float
    formatting (e.g. '1000000000000000.0', '1.0e-05') differs from Python's, so
    SQLite itself does the conversion."""
    return _SQLITE.execute("SELECT CAST(? AS TEXT)", (x,)).fetchone()[0]


def _sku_length(value) -> int:
    """length(sku) after SQLite stores `value` in a TEXT column."""
    if isinstance(value, bytes):
        return len(value)  # BLOB: counted in bytes
    if isinstance(value, str):
        return len(value.split("\x00", 1)[0])  # text: characters before any NUL
    if isinstance(value, float):
        return len(_real_text(value))
    return len(str(int(value)))  # int or bool, stored as its decimal text


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means the
    warehouse schema will accept it."""
    errors = []

    if not _bindable(order.id):
        errors.append(f"id {order.id!r} cannot be stored")

    if not _bindable(order.sku):
        errors.append(f"sku {order.sku!r} cannot be stored")
    elif _is_null(order.sku):
        errors.append("sku is required")
    else:
        length = _sku_length(order.sku)
        low, high = SKU_LENGTHS
        if not low <= length <= high:
            errors.append(f"sku must be {low} to {high} characters, got {length}: {order.sku!r}")

    quantity = _numeric(order.quantity)
    low, high = QUANTITIES
    if quantity is None or not low <= quantity <= high:
        errors.append(f"quantity must be a number from {low} to {high}, got {order.quantity!r}")

    if not (isinstance(order.region, str) and order.region in REGIONS):
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    priority = _numeric(order.priority)
    if priority is None or priority not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {order.priority!r}")

    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds max_quantity() into orders that fit.

    Full chunks of max_quantity() come first, then the remainder, with ids
    suffixed -1, -2, ... The quantities add up to the original. An order that
    already fits is returned as a one-item list holding the same object.
    Raises ValueError if an over-limit quantity is not an integer, or the id is
    not text, since the suffixes need a string id.
    """
    limit = max_quantity()
    quantity = _numeric(order.quantity)
    if quantity is None or quantity <= limit:
        return [order]
    if isinstance(order.quantity, bool) or not isinstance(order.quantity, int):
        raise ValueError(f"cannot split quantity {order.quantity!r}: it must be an integer")
    if not isinstance(order.id, str):
        raise ValueError(f"cannot split order id {order.id!r}: it must be text")

    chunks = []
    remaining = order.quantity
    while remaining > 0:
        size = min(limit, remaining)
        chunks.append(dataclasses.replace(order, id=f"{order.id}-{len(chunks) + 1}", quantity=size))
        remaining -= size
    return chunks
