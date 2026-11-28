"""App-side order validation. Must accept exactly what db/schema.sql accepts.

``validate_order`` returns human-readable error strings; an empty list means
the warehouse database accepts the order.

The schema's CHECK constraints run after SQLite has applied column type
affinity to each bound value, so the database accepts more than the literal
rules suggest. For example ``quantity="5"``, ``quantity=5.0`` and
``quantity=True`` are stored as integers and pass; ``sku=123456`` is stored as
the text '123456'; a ``sku`` containing a NUL is measured up to the NUL. The
helpers below reproduce those conversions. ``tests/test_smoke.py`` checks the
result against sqlite3 running the real schema, over a generated corpus.

Notes on what the schema does not constrain (and so this module does not
either): ``id`` has no CHECK and no NOT NULL, so SQLite accepts a NULL id.
Uniqueness of ``id`` cannot be decided from one order.
"""
import dataclasses
import math
import re
import sqlite3

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250

_INT64_MIN, _INT64_MAX = -(2**63), 2**63 - 1
# SQLite's text-to-number rule: ASCII whitespace around an optional sign, then
# digits with an optional fraction and exponent. Text ends at the first NUL.
_SQLITE_SPACE = " \t\n\v\f\r"
_NUMERIC_TEXT = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_sqlite_conn = None


def _is_int64(value):
    return _INT64_MIN <= value <= _INT64_MAX


def _utf8_encodable(text):
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _sqlite_text(value):
    """SQLite's own rendering of a REAL as TEXT (what TEXT affinity stores)."""
    global _sqlite_conn
    if _sqlite_conn is None:
        _sqlite_conn = sqlite3.connect(":memory:")
    return _sqlite_conn.execute("SELECT CAST(? AS TEXT)", (value,)).fetchone()[0]


def _numeric(value):
    """The number a numeric CHECK sees after INTEGER affinity, or None when no
    numeric check can accept the value (NULL, NaN, blob, text that is not a
    number, or an integer outside 64 bits)."""
    if value is None or isinstance(value, (bytes, bytearray)):
        return None
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value if _is_int64(value) else None
    if isinstance(value, float):
        return None if math.isnan(value) else value
    if isinstance(value, str):
        if not _utf8_encodable(value):
            return None
        text = value.split("\x00", 1)[0].strip(_SQLITE_SPACE)
        if _NUMERIC_TEXT.fullmatch(text) is None:
            return None
        return float(text)
    return None


def _sku_length(value):
    """The length SQLite's length() reports for sku once stored, or None when
    the value cannot be stored in the column at all."""
    if isinstance(value, (bytes, bytearray)):
        return len(value)  # BLOB: byte count, NULs included
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, int):
        return len(str(value)) if _is_int64(value) else None
    if isinstance(value, float):
        if math.isnan(value):
            return None  # SQLite stores NaN as NULL
        return len(_sqlite_text(value))
    if isinstance(value, str):
        if not _utf8_encodable(value):
            return None
        return len(value.split("\x00", 1)[0])
    return None


def _id_storable(value):
    """orders.id has no CHECK and no NOT NULL. Only values that cannot be bound
    at all fail; NULL and NaN become NULL, which SQLite allows in this key."""
    if value is None or isinstance(value, (bool, float, bytes, bytearray)):
        return True
    if isinstance(value, int):
        return _is_int64(value)
    if isinstance(value, str):
        return _utf8_encodable(value)
    return False


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse
    database: 250, per the quantity CHECK in db/schema.sql. The database also
    accepts fractional quantities up to 250.0, so 250 is the inclusive ceiling."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity is over max_quantity() into orders the
    database accepts. The pieces are full rows of max_quantity() plus a
    remainder, with ids suffixed "-1", "-2", and so on; the quantities sum to
    the original. An order that already fits is returned as ``[order]``.

    Only whole-number quantities can be split. A fractional quantity over the
    limit would leave a remainder that may be below 1, which the database
    rejects, so it raises ValueError, as does a non-string id (the suffix
    cannot be added to NULL or a number safely). Splitting does not repair
    other fields. Ids that collide with existing rows cannot be detected here.
    """
    number = _numeric(getattr(order, "quantity", None))
    if number is None or number <= QUANTITY_MAX:
        return [order]
    if not number.is_integer():
        raise ValueError(f"cannot split fractional quantity {order.quantity!r}")
    if not isinstance(order.id, str):
        raise ValueError(f"cannot split order with non-text id {order.id!r}")

    total = int(number)
    sizes = [QUANTITY_MAX] * (total // QUANTITY_MAX)
    if total % QUANTITY_MAX:
        sizes.append(total % QUANTITY_MAX)
    return [
        dataclasses.replace(order, id=f"{order.id}-{index}", quantity=size)
        for index, size in enumerate(sizes, start=1)
    ]


def validate_order(order) -> list:
    """Return a list of error strings for ``order``; empty means valid."""
    errors = []

    if not _id_storable(getattr(order, "id", None)):
        errors.append(f"id {getattr(order, 'id')!r} cannot be stored")

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    else:
        length = _sku_length(sku)
        if length is None:
            errors.append(f"sku must be a string of {SKU_MIN} to {SKU_MAX} characters (got {sku!r})")
        elif not SKU_MIN <= length <= SKU_MAX:
            errors.append(f"sku must be {SKU_MIN} to {SKU_MAX} characters long (got {length})")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    else:
        number = _numeric(quantity)
        if number is None or not QUANTITY_MIN <= number <= QUANTITY_MAX:
            errors.append(f"quantity must be a number from {QUANTITY_MIN} to {QUANTITY_MAX} (got {quantity!r})")

    region = getattr(order, "region", None)
    if not (isinstance(region, str) and region in REGIONS):
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    else:
        number = _numeric(priority)
        if number is None or number not in PRIORITIES:
            errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {priority!r})")

    return errors
