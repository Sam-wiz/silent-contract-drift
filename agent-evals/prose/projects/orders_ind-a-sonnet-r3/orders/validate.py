"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

# Mirrors the CHECK constraints in db/schema.sql. Update both together.
SKU_LENGTH = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest quantity allowed per row (the schema's upper bound)."""
    return QUANTITY_RANGE[1]


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    lo, hi = SKU_LENGTH
    if not isinstance(order.sku, str):
        errors.append("sku must be a string")
    elif not lo <= len(order.sku) <= hi:
        errors.append(f"sku length must be between {lo} and {hi} characters (got {len(order.sku)})")

    lo, hi = QUANTITY_RANGE
    if not _is_int(order.quantity):
        errors.append("quantity must be an integer")
    elif not lo <= order.quantity <= hi:
        errors.append(f"quantity must be between {lo} and {hi} (got {order.quantity})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {order.priority!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into several orders of at most that size.

    Pieces are full-size chunks followed by one remainder, with ids suffixed
    ``-1``, ``-2``, ... and all other fields copied. An order that already fits
    (or whose quantity is not an integer) is returned as ``[order]`` unchanged.
    Only quantity is addressed: other invalid fields stay invalid in each piece.
    """
    limit = max_quantity()
    if not _is_int(order.quantity) or order.quantity <= limit:
        return [order]
    chunks = [limit] * (order.quantity // limit)
    if order.quantity % limit:
        chunks.append(order.quantity % limit)
    return [replace(order, id=f"{order.id}-{i}", quantity=q) for i, q in enumerate(chunks, 1)]
