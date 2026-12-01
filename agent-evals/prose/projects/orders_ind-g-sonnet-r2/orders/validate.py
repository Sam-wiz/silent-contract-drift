"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

# Mirrors the CHECK constraints in db/schema.sql. Keep in sync with it.
SKU_LEN = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the per-row quantity limit that validate_order enforces."""
    return QUANTITY_RANGE[1]


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be text")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be text")
    elif not SKU_LEN[0] <= len(sku) <= SKU_LEN[1]:
        errors.append(
            f"sku must be {SKU_LEN[0]}-{SKU_LEN[1]} characters long (got {len(sku)})"
        )

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_RANGE[0] <= qty <= QUANTITY_RANGE[1]:
        errors.append(
            f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]} (got {qty})"
        )

    region = order.region
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = order.priority
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {priority!r})"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into several orders of at most that size.

    Pieces have ids suffixed -1, -2, ... and quantities that sum to the original,
    all other fields copied. Returns [order] unchanged if it already fits, or if
    quantity or id is not valid (splitting can't fix that, and the problem should
    still surface in validate_order).
    """
    limit = max_quantity()
    qty = order.quantity
    if not _is_int(qty) or qty <= limit or not isinstance(order.id, str):
        return [order]
    pieces = []
    n = 1
    while qty > 0:
        chunk = min(limit, qty)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        qty -= chunk
        n += 1
    return pieces
