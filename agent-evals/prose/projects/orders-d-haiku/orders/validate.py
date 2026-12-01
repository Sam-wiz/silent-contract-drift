"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
VALID_PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry.

    This is the upper bound of the `quantity` CHECK in db/schema.sql.
    """
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but True/False are not integers here.
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split `order` into orders whose quantities the database accepts.

    If `order.quantity` is an integer above `max_quantity()`, return
    consecutive orders of `max_quantity()` each, with a final remainder row if
    needed. Their ids are `<id>-1`, `<id>-2`, and so on. The total quantity is
    preserved.

    Any other order, including one whose quantity is invalid for a reason
    other than being too large, is returned unchanged as `[order]`. Splitting
    does not validate the other fields; pass each result through validate_order.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return parts


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid.

    Mirrors the CHECK constraints and NOT NULL rules in db/schema.sql.
    `id` is unconstrained in the schema, so it is not checked here.
    """
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= max_quantity():
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {max_quantity()}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {region!r}"
        )

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in VALID_PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, VALID_PRIORITIES))}, got {priority}"
        )

    return errors
