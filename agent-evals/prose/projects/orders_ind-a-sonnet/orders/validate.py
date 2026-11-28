"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace


MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16
MIN_QUANTITY = 1
MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the per-row quantity limit enforced by validate_order."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. `id` has no CHECK, so it
    is not validated.
    """
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not MIN_SKU_LENGTH <= len(sku) <= MAX_SKU_LENGTH:
        errors.append(f"sku must be {MIN_SKU_LENGTH} to {MAX_SKU_LENGTH} characters long (got {len(sku)})")

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not MIN_QUANTITY <= quantity <= MAX_QUANTITY:
        errors.append(f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY} (got {quantity})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    priority = order.priority
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(f"priority must be 0, 1 or 2 (got {priority!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into orders that fit the limit.

    Pieces keep every field except `id` (suffixed -1, -2, ...) and `quantity`;
    quantities sum to the original, each full piece is max_quantity() and the
    last holds the remainder. An order that already fits, or whose quantity is
    not an integer (nothing sensible to split), is returned as [order].
    Other fields are not checked; run validate_order on the pieces.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]
    pieces = []
    remaining = quantity
    n = 1
    while remaining > 0:
        take = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        remaining -= take
        n += 1
    return pieces
