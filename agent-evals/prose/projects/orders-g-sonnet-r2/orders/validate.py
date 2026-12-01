"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

# Mirror db/schema.sql; update together with it.
SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry in the warehouse database."""
    return QUANTITY_MAX


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are validated as
    given (no stripping or case-folding), because the database sees them as is.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be a string")

    if not isinstance(order.sku, str):
        errors.append("sku is required and must be a string")
    elif not SKU_MIN_LEN <= len(order.sku) <= SKU_MAX_LEN:
        errors.append(f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters (got {len(order.sku)})")

    if not _is_int(order.quantity):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_MIN <= order.quantity <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {order.quantity})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    if not _is_int(order.priority):
        errors.append("priority is required and must be an integer")
    elif order.priority not in PRIORITIES:
        errors.append(f"priority must be 0, 1 or 2 (got {order.priority})")

    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into orders the database accepts.

    Returns `[order]` unchanged if the quantity already fits (or is not an
    integer, in which case validate_order reports it). Otherwise returns new
    orders with ids `<id>-1`, `<id>-2`, ..., each carrying at most
    max_quantity() units, summing to the original quantity; all other fields
    are copied.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= max_quantity():
        return [order]
    limit = max_quantity()
    parts = []
    remaining = quantity
    n = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        remaining -= chunk
        n += 1
    return parts
