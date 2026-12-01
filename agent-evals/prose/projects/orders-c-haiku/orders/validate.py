"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The schema is SQLite. Its columns have type affinity, so a value is coerced
before the CHECK constraints run (for example quantity '5' is stored as 5 and
quantity 5.5 is stored as REAL 5.5, which passes the quantity CHECK). The helpers
below mirror that coercion. tests/test_smoke.py checks the result against an
in-memory SQLite database built from db/schema.sql.
"""
import math
import re
import sqlite3
from dataclasses import replace

from .models import Order

# Limits mirror the CHECK constraints in db/schema.sql (2026-09 revision).
SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


# SQLite converts TEXT to a number for INTEGER-affinity columns only when it
# looks like a numeric literal (surrounding spaces allowed).
_NUMERIC_TEXT = re.compile(r"\s*[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?\s*")

_CONN = None


def _sqlite():
    global _CONN
    if _CONN is None:
        _CONN = sqlite3.connect(":memory:")
    return _CONN


def _integer_affinity(value):
    """Value as stored in an INTEGER-affinity column. None means NULL."""
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return None  # SQLite stores NaN as NULL
        return int(value) if value.is_integer() else value
    if isinstance(value, str) and _NUMERIC_TEXT.fullmatch(value):
        number = float(value)
        return int(number) if number.is_integer() else number
    return value  # non-numeric text or other types: left as-is, fails range checks


def _text_affinity(value):
    """Value as stored in a TEXT-affinity column. None means NULL."""
    if value is None:
        return None
    if isinstance(value, bool):
        return str(int(value))
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if math.isnan(value):
            return None
        # SQLite's REAL -> TEXT rendering changes with exponent and version,
        # so let SQLite produce it rather than reimplementing it.
        return _sqlite().execute("SELECT CAST(? AS TEXT)", (value,)).fetchone()[0]
    return value  # str, bytes (BLOB, no conversion), or other types


def _is_number_in(value, low, high):
    return isinstance(value, (int, float)) and low <= value <= high


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds QUANTITY_MAX into accepted pieces.

    Returns [order] unchanged if the quantity already fits or is not a finite
    number (validate_order reports those). Otherwise returns the fewest pieces
    that each fit, with ids suffixed -1, -2, ... and quantities spread as
    evenly as possible, so no piece is left too small to be accepted.
    """
    quantity = _integer_affinity(order.quantity)
    if not isinstance(quantity, (int, float)) or not math.isfinite(quantity):
        return [order]
    if quantity <= QUANTITY_MAX:
        return [order]

    pieces = int(-(-quantity // QUANTITY_MAX))  # ceil(quantity / QUANTITY_MAX)
    if isinstance(quantity, int):
        base, extra = divmod(quantity, pieces)
        sizes = [base + 1] * extra + [base] * (pieces - extra)
    else:
        sizes = [quantity / pieces] * pieces

    return [
        replace(order, id=f"{order.id}-{n}", quantity=size)
        for n, size in enumerate(sizes, start=1)
    ]


def validate_order(order) -> list:
    """Return human-readable errors for an order; an empty list means valid."""
    errors = []

    sku = _text_affinity(order.sku)
    if sku is None:
        errors.append("sku is required")
    elif isinstance(sku, bytes):
        if not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
            errors.append(f"sku must be {SKU_MIN_LENGTH} to {SKU_MAX_LENGTH} bytes, got {len(sku)}")
    elif not isinstance(sku, str):
        errors.append(f"sku must be text, got {order.sku!r}")
    elif not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH} to {SKU_MAX_LENGTH} characters, "
            f"got {len(sku)}: {order.sku!r}"
        )

    quantity = _integer_affinity(order.quantity)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_number_in(quantity, QUANTITY_MIN, QUANTITY_MAX):
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {order.quantity!r}"
        )

    region = _text_affinity(order.region)
    if region is None:
        errors.append("region is required")
    elif not (isinstance(region, str) and region in REGIONS):
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    priority = _integer_affinity(order.priority)
    if priority is None:
        errors.append("priority is required")
    elif not (isinstance(priority, (int, float)) and priority in PRIORITIES):
        errors.append(f"priority must be 0, 1 or 2, got {order.priority!r}")

    return errors
