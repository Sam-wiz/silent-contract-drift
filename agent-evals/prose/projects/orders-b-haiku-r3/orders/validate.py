"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

# Mirrors the CHECKs and NOT NULLs in db/schema.sql.
SKU_MIN, SKU_MAX = 6, 16
QTY_MIN = 1
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry (schema: quantity BETWEEN 1 AND 250)."""
    return 250


QTY_MAX = max_quantity()


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but True/False are not integers here.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN <= len(sku) <= SKU_MAX:
        errors.append(f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {len(sku)}")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QTY_MIN <= quantity <= QTY_MAX:
        errors.append(f"quantity must be between {QTY_MIN} and {QTY_MAX}, got {quantity}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}")

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into rows the database accepts.

    Pieces are full `max_quantity()` rows plus one remainder row, with ids suffixed
    `-1`, `-2`, ... Other fields are copied unchanged. An order that already fits is
    returned as `[order]`, the same object. Raises ValueError if quantity is not an integer.
    """
    quantity = order.quantity
    if not _is_int(quantity):
        raise ValueError(f"cannot split: quantity must be an integer, got {type(quantity).__name__}")
    limit = max_quantity()
    if quantity <= limit:
        return [order]

    pieces = []
    remaining = quantity
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{len(pieces) + 1}", quantity=chunk))
        remaining -= chunk
    return pieces
