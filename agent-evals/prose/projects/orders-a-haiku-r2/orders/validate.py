"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The rules mirror the NOT NULL and CHECK constraints in db/schema.sql, including
SQLite's type affinity: the database coerces some values before the CHECKs run
(for example the text '5' becomes quantity 5), so the app accepts those too.
tests/test_smoke.py checks this against a real SQLite database.
"""
import math
import re
import sqlite3
from dataclasses import replace

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")
SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
PRIORITIES = (0, 1, 2)
DEFAULT_PRIORITY = 0

# Whitespace SQLite ignores around numeric text.
_SQLITE_SPACE = " \t\n\v\f\r"
_NUMERIC_TEXT = re.compile(r"[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?")


def _as_number(value):
    """The number SQLite compares for an INTEGER-affinity column.

    Returns None when the value is NULL, NaN (stored as NULL), or text that is
    not numeric. Those all fail the column's CHECK.
    """
    if value is None or isinstance(value, bytes):
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return None if math.isnan(value) else value
    if isinstance(value, str):
        text = value.strip(_SQLITE_SPACE)
        if _NUMERIC_TEXT.fullmatch(text):
            if re.search(r"[.eE]", text):
                return float(text)
            return int(text)
    return None


_sqlite_conn = None


def _sqlite_real_text(value):
    """Text SQLite produces when a REAL is coerced to TEXT.

    SQLite's float formatting is not reproducible from Python's float
    formatting, so ask SQLite itself.
    """
    global _sqlite_conn
    if _sqlite_conn is None:
        _sqlite_conn = sqlite3.connect(":memory:")
    return _sqlite_conn.execute("SELECT CAST(? AS TEXT)", (value,)).fetchone()[0]


def _sku_length(value):
    """length(sku) as SQLite computes it after TEXT-affinity coercion.

    Returns None for NULL or a value SQLite cannot store as text or blob.
    """
    if value is None:
        return None
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, bytes):
        return len(value)
    if isinstance(value, int):
        return len(str(value))
    if isinstance(value, float):
        if math.isnan(value):
            return None
        if math.isinf(value):
            return 3 if value > 0 else 4  # 'Inf' / '-Inf'
        return len(_sqlite_real_text(value))
    if isinstance(value, str):
        return len(value)
    return None


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry.

    This is the inclusive upper bound of the quantity CHECK in db/schema.sql.
    """
    return QUANTITY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds max_quantity() into several orders.

    Each piece carries max_quantity() units except the last, which carries the
    remainder. Pieces are numbered from the original id: "<id>-1", "<id>-2", ...
    An order that already fits (or whose quantity is not a number) is returned
    unchanged, as a one-element list. Raises ValueError if the order is over the
    limit but cannot be split into whole units, or its id is not a string.
    """
    qty = _as_number(order.quantity)
    if qty is None or qty <= max_quantity():
        return [order]
    if qty != int(qty):
        raise ValueError(f"cannot split non-integer quantity {order.quantity!r}")
    if not isinstance(order.id, str):
        raise ValueError(f"cannot number pieces of non-string id {order.id!r}")

    total = int(qty)
    limit = max_quantity()
    pieces = []
    remaining = total
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(chunk)
        remaining -= chunk
    return [
        replace(order, id=f"{order.id}-{number}", quantity=chunk)
        for number, chunk in enumerate(pieces, start=1)
    ]


def validate_order(order) -> list:
    """Return human-readable errors for an order; an empty list means valid."""
    errors = []

    # id: the schema puts no constraint on it beyond being the primary key.
    # SQLite accepts NULL and any type there, and duplicates can only be
    # detected at insert time, so nothing is checked here.

    sku = getattr(order, "sku", None)
    sku_len = _sku_length(sku)
    if sku is None:
        errors.append("sku is required")
    elif sku_len is None:
        errors.append(f"sku must be text, got {sku!r}")
    elif not SKU_MIN <= sku_len <= SKU_MAX:
        errors.append(
            f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {sku_len}"
        )

    quantity = getattr(order, "quantity", None)
    qty = _as_number(quantity)
    if quantity is None:
        errors.append("quantity is required")
    elif qty is None:
        errors.append(f"quantity must be a number, got {quantity!r}")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity!r}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not (isinstance(region, str) and region in REGIONS):
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {region!r}"
        )

    priority = getattr(order, "priority", DEFAULT_PRIORITY)
    prio = _as_number(priority)
    if priority is None:
        errors.append("priority is required")
    elif prio is None or prio not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}"
        )

    return errors
