"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule mirrors one constraint in db/schema.sql:

- id: TEXT PRIMARY KEY, no CHECK, so it is not checked here.
- sku: NOT NULL, length(sku) BETWEEN 6 AND 16. SQLite's length() on TEXT
  counts characters before the first NUL, so we do the same.
- quantity: INTEGER NOT NULL, BETWEEN 1 AND 250.
- region: TEXT NOT NULL, IN ('NA', 'EU', 'APAC', 'LATAM'). Case-sensitive, no trimming.
- priority: INTEGER NOT NULL DEFAULT 0, IN (0, 1, 2).

Deliberate departures from raw SQLite coercion: sku and region must be str,
and quantity and priority must be int (bool is rejected). SQLite would
silently coerce some of these (e.g. 5.0 -> 5, or 123456 -> '123456' for sku),
and it would store a non-integer such as 5.5 in quantity because the CHECK
still passes. Those are not intended inputs, so they are rejected here.
"""

from dataclasses import replace

SKU_MIN, SKU_MAX = 6, 16
QTY_MIN, QTY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _sql_length(text: str) -> int:
    """Length as SQLite's length() reports it: characters before the first NUL."""
    nul = text.find("\x00")
    return len(text) if nul < 0 else nul


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Largest quantity a single order row may carry (the schema's upper CHECK bound, 250)."""
    return QTY_MAX


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be text, got {type(sku).__name__}")
    else:
        n = _sql_length(sku)
        if not SKU_MIN <= n <= SKU_MAX:
            errors.append(f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {n}")

    qty = order.quantity
    if qty is None:
        errors.append("quantity is required")
    elif not _is_int(qty):
        errors.append(f"quantity must be an integer, got {qty!r}")
    elif not QTY_MIN <= qty <= QTY_MAX:
        errors.append(f"quantity must be between {QTY_MIN} and {QTY_MAX}, got {qty}")

    region = order.region
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str):
        errors.append(f"region must be text, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    prio = order.priority
    if prio is None:
        errors.append("priority is required")
    elif not _is_int(prio):
        errors.append(f"priority must be an integer, got {prio!r}")
    elif prio not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {prio}")

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds the per-row limit into orders that fit.

    Chunks are `max_quantity()` units each, with the remainder in the last chunk.
    Ids are the original id with `-1`, `-2`, ... appended. An order that already
    fits, or whose quantity is not an integer, is returned as `[order]` unchanged;
    other fields are copied as-is and are not validated here.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    pieces = []
    remaining = qty
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return pieces
