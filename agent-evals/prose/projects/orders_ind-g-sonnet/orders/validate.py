"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16
MIN_QUANTITY = 1
MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the per-row quantity limit enforced by validate_order (db/schema.sql)."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    if not isinstance(order.sku, str):
        errors.append("sku must be a string")
    elif not MIN_SKU_LENGTH <= len(order.sku) <= MAX_SKU_LENGTH:
        errors.append(f"sku length must be between {MIN_SKU_LENGTH} and {MAX_SKU_LENGTH} (got {len(order.sku)})")

    if not _is_int(order.quantity):
        errors.append("quantity must be an integer")
    elif not MIN_QUANTITY <= order.quantity <= MAX_QUANTITY:
        errors.append(f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY} (got {order.quantity})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {order.priority!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into several valid orders.

    Pieces keep every field except id (suffixed -1, -2, ...) and quantity; each
    holds max_quantity() units except the last, which holds the remainder.
    Returns [order] unchanged if the quantity already fits, or if the order
    cannot be fixed by splitting (non-integer quantity, non-string id, or an
    error in another field), so validate_order still reports the real problem.
    """
    from dataclasses import replace

    limit = max_quantity()
    if not _is_int(order.quantity) or order.quantity <= limit:
        return [order]
    if not isinstance(order.id, str) or validate_order(replace(order, quantity=1)):
        return [order]

    pieces = []
    remaining = order.quantity
    n = 1
    while remaining > 0:
        qty = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=qty))
        remaining -= qty
        n += 1
    return pieces
