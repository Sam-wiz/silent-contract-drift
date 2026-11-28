"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one column of db/schema.sql. The contract is over the
types the Order model declares: str for id/sku/region, int for quantity and
priority (bool counts as int, as it does in SQLite). Values outside those
types are rejected even where SQLite would coerce them (e.g. quantity 5.0 or
"5"); tests/test_smoke.py checks the in-type cases against a real SQLite
database built from schema.sql.
"""

from dataclasses import replace

from .models import Order

SKU_MIN, SKU_MAX = 6, 16  # matches db/schema.sql (2026-09 update)
QTY_MIN, QTY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest ``quantity`` one order row may carry in the warehouse database."""
    return QTY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds ``max_quantity()`` into database-sized rows.

    Chunks are filled to the limit, with a smaller remainder last, so the
    quantities sum to the original. Ids become ``<id>-1``, ``<id>-2``, ... and
    every other field is copied. An order that already fits is returned as a
    one-item list containing the same object, unchanged. Orders that cannot be
    split safely (a non-integer quantity or a non-string id) are also returned
    unchanged; ``validate_order`` will report them.
    The split rows are not validated here, and their ids are not checked
    against existing rows.
    """
    quantity = order.quantity
    if not isinstance(quantity, int) or not isinstance(order.id, str):
        return [order]
    if quantity <= QTY_MAX:
        return [order]

    rows = []
    remaining = quantity
    part = 1
    while remaining > 0:
        take = min(QTY_MAX, remaining)
        rows.append(replace(order, id=f"{order.id}-{part}", quantity=take))
        remaining -= take
        part += 1
    return rows


def _sqlite_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters up to the first NUL byte.
    nul = text.find("\x00")
    return len(text) if nul < 0 else nul


def validate_order(order) -> list:
    """Return human-readable errors for ``order``; an empty list means valid."""
    errors = []

    # id TEXT PRIMARY KEY. The database also rejects duplicate ids, which a
    # single order cannot check; that stays a database concern.
    order_id = getattr(order, "id", None)
    if order_id is None:
        errors.append("id is required")
    elif not isinstance(order_id, str):
        errors.append("id must be a string")

    # sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16)
    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    else:
        n = _sqlite_length(sku)
        if not SKU_MIN <= n <= SKU_MAX:
            errors.append(f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {n}")

    # quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250)
    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not isinstance(quantity, int):
        errors.append("quantity must be a whole number")
    elif not QTY_MIN <= quantity <= QTY_MAX:
        errors.append(f"quantity must be {QTY_MIN}-{QTY_MAX}, got {quantity}")

    # region TEXT NOT NULL CHECK (region IN ('NA', 'EU', 'APAC', 'LATAM')); case-sensitive
    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str):
        errors.append("region must be a string")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    # priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not isinstance(priority, int):
        errors.append("priority must be a whole number")
    elif priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {priority}")

    return errors
