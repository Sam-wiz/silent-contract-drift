"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors these constraints from db/schema.sql:

- sku       TEXT    NOT NULL, length(sku) BETWEEN 6 AND 16
- quantity  INTEGER NOT NULL, quantity BETWEEN 1 AND 250
- region    TEXT    NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')  (case-sensitive)
- priority  INTEGER NOT NULL DEFAULT 0, priority IN (0, 1, 2)

Deliberate choices where the type rules are stricter than SQLite's coercion:
values must have the Python type the column expects (str for text, int for
integers; bool is rejected). ``id`` has no constraint in the schema beyond
TEXT PRIMARY KEY, so it is not checked here.
"""

from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_MIN, SKU_MAX = 6, 16
QTY_MIN, QTY_MAX = 1, 250


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (the schema's CHECK upper bound)."""
    return QTY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable error strings; an empty list means the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    else:
        # SQLite's length() counts characters only up to the first NUL.
        length = len(sku.split("\x00", 1)[0])
        if not SKU_MIN <= length <= SKU_MAX:
            errors.append(
                f"sku must be {SKU_MIN}-{SKU_MAX} characters (got {length})"
            )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QTY_MIN <= quantity <= QTY_MAX:
        errors.append(
            f"quantity must be between {QTY_MIN} and {QTY_MAX} (got {quantity})"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append("priority must be an integer")
    elif priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {priority})")

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds ``max_quantity()`` into accepted rows.

    Full rows of ``max_quantity()`` units are produced first and the remainder
    last, with ids suffixed ``-1``, ``-2``, and so on. The total quantity is
    preserved. An order that already fits, or whose quantity is not an integer
    above the limit, is returned as ``[order]`` unchanged.
    """
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity) or quantity <= QTY_MAX:
        return [order]

    parts = []
    remaining = quantity
    while remaining > 0:
        chunk = min(QTY_MAX, remaining)
        parts.append(chunk)
        remaining -= chunk
    return [
        replace(order, id=f"{order.id}-{i}", quantity=chunk)
        for i, chunk in enumerate(parts, start=1)
    ]
