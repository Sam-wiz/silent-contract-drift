"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the CHECK constraints in db/schema.sql. If the schema changes, change
this too. Values are checked as given: no stripping or case-folding, because
the database sees the raw value.
"""

from dataclasses import replace

SKU_LEN = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (see db/schema.sql)."""
    return QUANTITY_RANGE[1]


def _is_int(value) -> bool:
    return isinstance(value, int)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid."""
    errors = []

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be text")
    elif not SKU_LEN[0] <= len(sku) <= SKU_LEN[1]:
        errors.append(
            f"sku length must be between {SKU_LEN[0]} and {SKU_LEN[1]} "
            f"characters (got {len(sku)})"
        )

    quantity = order.quantity
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_RANGE[0] <= quantity <= QUANTITY_RANGE[1]:
        errors.append(
            f"quantity must be between {QUANTITY_RANGE[0]} and "
            f"{QUANTITY_RANGE[1]} (got {quantity})"
        )

    region = order.region
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = order.priority
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {priority!r})"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into rows the database accepts.

    Returns `[order]` unchanged if its quantity is not above `max_quantity()`
    (including quantities that are invalid for other reasons; use
    `validate_order` for those). Otherwise returns new orders with ids suffixed
    `-1`, `-2`, ...; every piece but the last carries `max_quantity()` and the
    quantities sum to the original. Other fields are copied as is. Each piece
    is only as valid as the rest of the original order.
    """
    limit = max_quantity()
    quantity = order.quantity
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
