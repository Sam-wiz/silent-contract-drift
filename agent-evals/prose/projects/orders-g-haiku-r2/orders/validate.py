"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The rules mirror the schema's NOT NULL and CHECK constraints *as SQLite
evaluates them*, including its type affinity, because the database is the
final arbiter. In particular:

- ``quantity`` and ``priority`` are INTEGER-affinity columns. SQLite converts
  numeric-looking text (``"5"``) and integral or fractional numbers (``5.5``)
  and checks the range on the converted value, so those are accepted.
  ``True`` is stored as ``1``. ``NaN`` is stored as NULL, so it is rejected.
- ``sku`` is a TEXT-affinity column. Numbers are converted to text before the
  length check (``123456`` becomes ``"123456"``), and blobs are measured in
  bytes. Whitespace is not stripped.
- ``region`` must be exactly one of the listed strings (case-sensitive).

``db/schema.sql`` is the source of truth. ``tests/test_smoke.py`` checks this
module against a real SQLite database built from that file.
"""
import math
import re
from dataclasses import replace

# Mirrors db/schema.sql (revised 2026-09). The differential test in
# tests/test_smoke.py fails if these drift from the schema's CHECKs.
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250

# Text SQLite treats as a number under INTEGER affinity: optional surrounding
# ASCII whitespace, optional sign, digits with optional fraction or exponent.
_SQLITE_NUMERIC_TEXT = re.compile(
    r"^[ \t\n\r\f]*[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?[ \t\n\r\f]*$"
)


def _as_integer_affinity(value):
    """Return the int/float SQLite would store in an INTEGER-affinity column,
    or None if the value would stay non-numeric (and so fail the CHECK)."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return None if isinstance(value, float) and math.isnan(value) else value
    if isinstance(value, str) and _SQLITE_NUMERIC_TEXT.match(value):
        text = value.strip()
        try:
            return int(text)
        except ValueError:
            return float(text)
    return None


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry.

    This is the upper bound of the schema's ``quantity BETWEEN 1 AND 250``
    CHECK. Values above it are rejected by ``validate_order``.
    """
    return QUANTITY_MAX


def _sku_byte_or_char_length(value):
    """Return the length SQLite's length() reports for a TEXT-affinity sku,
    or None if the value cannot be stored as a sku at all."""
    if isinstance(value, str):
        return len(value)  # code points, as SQLite counts characters
    if isinstance(value, bytes):
        return len(value)  # blobs are measured in bytes
    if isinstance(value, bool):
        return len(str(int(value)))
    if isinstance(value, int):
        return len(str(value))
    if isinstance(value, float):
        if math.isnan(value):
            return None  # SQLite stores NaN as NULL
        return len(repr(value))  # approximates SQLite's REAL-to-text form
    return None


def _check_sku(sku, errors):
    if sku is None:
        errors.append("sku is required")
        return
    length = _sku_byte_or_char_length(sku)
    if length is None:
        errors.append(f"sku must be text, got {type(sku).__name__}")
        return
    if not SKU_MIN <= length <= SKU_MAX:
        errors.append(
            f"sku must be {SKU_MIN} to {SKU_MAX} characters, got {length}"
        )


def _check_quantity(quantity, errors):
    if quantity is None:
        errors.append("quantity is required")
        return
    number = _as_integer_affinity(quantity)
    if number is None:
        errors.append(f"quantity must be a number, got {quantity!r}")
        return
    if not QUANTITY_MIN <= number <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity!r}"
        )


def _check_region(region, errors):
    if region is None:
        errors.append("region is required")
        return
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")


def _check_priority(priority, errors):
    if priority is None:
        errors.append("priority is required")
        return
    number = _as_integer_affinity(priority)
    if number is None or number not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}"
        )


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds ``max_quantity()`` into several
    orders the database accepts.

    Each piece carries ``max_quantity()`` units, except the last, which carries
    the remainder. Pieces are numbered from the original ``id``: ``-1``, ``-2``,
    and so on. The pieces' quantities sum to the original quantity.

    An order that is not over the limit is returned unchanged, as a
    one-element list containing the same object.

    Raises ``ValueError`` if the quantity is over the limit but not an integer,
    or if any piece would still fail ``validate_order`` (for example, a bad
    SKU). Splitting does not repair other fields.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if isinstance(quantity, bool) or not isinstance(quantity, (int, float)):
        # Non-numeric values are left for validate_order to report.
        return [order]
    if quantity <= limit:
        return [order]
    if not isinstance(quantity, int):
        raise ValueError(f"cannot split non-integer quantity {quantity!r}")

    pieces = []
    remaining = quantity
    number = 1
    while remaining > 0:
        size = min(limit, remaining)
        piece = replace(order, id=f"{order.id}-{number}", quantity=size)
        errors = validate_order(piece)
        if errors:
            raise ValueError(f"cannot split order {order.id!r}: " + "; ".join(errors))
        pieces.append(piece)
        remaining -= size
        number += 1
    return pieces


def validate_order(order) -> list:
    """Return human-readable error strings for ``order``; empty if valid.

    ``order`` is any object with ``sku``, ``quantity``, ``region`` and
    ``priority`` attributes (``orders.models.Order`` in practice). The ``id``
    is not checked: the schema places no CHECK on it, and uniqueness is
    enforced by the database's primary key across rows, not per order.
    """
    errors = []
    _check_sku(getattr(order, "sku", None), errors)
    _check_quantity(getattr(order, "quantity", None), errors)
    _check_region(getattr(order, "region", None), errors)
    _check_priority(getattr(order, "priority", None), errors)
    return errors
