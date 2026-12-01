"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16
MIN_QUANTITY = 1
MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the per-row quantity limit enforced by validate_order (and the DB)."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK/NOT NULL constraints in db/schema.sql. No normalization
    is applied (no stripping, no case folding): the database sees raw values.
    """
    errors = []

    if order.id is None:
        errors.append("id is required")

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not MIN_SKU_LENGTH <= len(sku) <= MAX_SKU_LENGTH:
        errors.append(
            f"sku must be {MIN_SKU_LENGTH}-{MAX_SKU_LENGTH} characters (got {len(sku)})"
        )

    quantity = order.quantity
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not MIN_QUANTITY <= quantity <= MAX_QUANTITY:
        errors.append(
            f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY} (got {quantity})"
        )

    region = order.region
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = order.priority
    if priority is None:
        errors.append("priority must not be null")
    elif not _is_int(priority) or priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {priority!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over `max_quantity()` into several orders of at most that size.

    Chunks are filled to the limit in order, with the remainder last, so the
    quantities sum to the original. Ids get a `-1`, `-2`, ... suffix; all other
    fields are copied. Returned unchanged as `[order]` if the quantity already
    fits, is not a valid integer, or the order has no id to suffix. Only the
    quantity is fixed: other invalid fields stay invalid in every piece.
    """
    quantity = order.quantity
    if order.id is None or not _is_int(quantity) or quantity <= MAX_QUANTITY:
        return [order]
    pieces = []
    remaining = quantity
    n = 1
    while remaining > 0:
        chunk = min(remaining, MAX_QUANTITY)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        remaining -= chunk
        n += 1
    return pieces
