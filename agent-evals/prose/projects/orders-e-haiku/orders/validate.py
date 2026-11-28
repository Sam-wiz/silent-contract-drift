"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Rules mirror the `orders` table in db/schema.sql (last synced 2026-09 schema):
  sku       NOT NULL, length 6..16
  quantity  NOT NULL, 1..250
  region    NOT NULL, one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive, no trimming)
  priority  NOT NULL, default 0, one of 0, 1, 2
  id        TEXT PRIMARY KEY with no CHECK, so any id is accepted here.
            Uniqueness is a cross-row rule and is not checked per order.

Type handling follows SQLite, not Python. Each value is first stored in a
column with the same type affinity as the schema, so SQLite performs the same
conversions the warehouse does (for example, quantity "5" becomes 5, and sku
123456 becomes "123456"). The CHECK rules are then applied to the stored value.
This means fractional quantities such as 5.5 are accepted, because the schema
does not reject them. Tightening that is a schema change for the data team.

Length follows SQLite's length() on text: it counts characters up to the
first NUL character. The sku is checked as given, not normalized.
"""
import sqlite3
from dataclasses import replace

SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)

_MISSING = object()


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry.

    This is the schema's upper bound on `quantity` (BETWEEN 1 AND 250). A test
    checks it against db/schema.sql so the two cannot drift apart.
    """
    return QUANTITY_MAX


def _stored(value, column_type):
    """Return the value as SQLite stores it in a column of this type.

    Returns _MISSING if SQLite cannot bind the value at all, which means the
    warehouse would reject it too.
    """
    try:
        conn = sqlite3.connect(":memory:")
        try:
            conn.execute(f"CREATE TABLE t (v {column_type})")
            conn.execute("INSERT INTO t (v) VALUES (?)", (value,))
            (stored,) = conn.execute("SELECT v FROM t").fetchone()
            return stored
        finally:
            conn.close()
    except (sqlite3.Error, OverflowError):
        return _MISSING


def _sku_length(stored):
    if isinstance(stored, bytes):
        return len(stored)
    return len(stored.split("\x00", 1)[0])  # SQLite length() stops at NUL


def validate_order(order) -> list:
    """Return human-readable errors for an order; an empty list means valid."""
    errors = []

    sku = _stored(getattr(order, "sku", None), "TEXT")
    if sku is None:
        errors.append("sku is required")
    elif sku is _MISSING:
        errors.append(f"sku cannot be stored as text: {getattr(order, 'sku', None)!r}")
    else:
        length = _sku_length(sku)
        if not SKU_MIN <= length <= SKU_MAX:
            errors.append(
                f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {length}"
            )

    quantity = _stored(getattr(order, "quantity", None), "INTEGER")
    if quantity is None:
        errors.append("quantity is required")
    elif quantity is _MISSING or not isinstance(quantity, (int, float)):
        errors.append(f"quantity must be a number, got {getattr(order, 'quantity', None)!r}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, "
            f"got {quantity}"
        )

    region = _stored(getattr(order, "region", None), "TEXT")
    if region is None:
        errors.append("region is required")
    elif region is _MISSING or not isinstance(region, str) or region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, "
            f"got {getattr(order, 'region', None)!r}"
        )

    priority = _stored(getattr(order, "priority", None), "INTEGER")
    if priority is None:
        errors.append("priority is required")
    elif priority is _MISSING or not isinstance(priority, (int, float)):
        errors.append(f"priority must be a number, got {getattr(order, 'priority', None)!r}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, "
            f"got {priority}"
        )

    return errors


MAX_SPLIT_PARTS = 1000  # guard against absurd quantities producing huge lists


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into several orders.

    Returns [order] unchanged (the same object) if the quantity already fits,
    or if it is not a number SQLite would store as one; validate_order reports
    those. Otherwise returns pieces of at most max_quantity() units, with ids
    suffixed -1, -2, ... The pieces sum to the original quantity, and every
    other field is copied unchanged. The suffixed ids are not checked against
    existing orders for collisions; that is a cross-row rule for the database.

    Raises ValueError if the quantity is fractional (units cannot be split
    fractionally) or would need more than MAX_SPLIT_PARTS pieces.
    """
    stored = _stored(getattr(order, "quantity", None), "INTEGER")
    if not isinstance(stored, (int, float)) or stored <= QUANTITY_MAX:
        return [order]
    if not float(stored).is_integer():
        raise ValueError(f"cannot split fractional quantity {stored!r}")

    total = int(stored)
    parts = -(-total // QUANTITY_MAX)  # ceiling division
    if parts > MAX_SPLIT_PARTS:
        raise ValueError(
            f"quantity {total} would need {parts} orders; limit is {MAX_SPLIT_PARTS}"
        )

    pieces = []
    remaining = total
    for index in range(1, parts + 1):
        chunk = min(QUANTITY_MAX, remaining)
        remaining -= chunk
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
    return pieces
