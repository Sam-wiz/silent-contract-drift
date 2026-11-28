"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

from .models import Order

SKU_LENGTH = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the per-row quantity limit that `validate_order` enforces."""
    return QUANTITY_RANGE[1]


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are checked as
    given (no stripping or case folding), because that is what the database
    would see.
    """
    errors = []

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_LENGTH[0] <= len(sku) <= SKU_LENGTH[1]:
        errors.append(
            f"sku length must be between {SKU_LENGTH[0]} and {SKU_LENGTH[1]} "
            f"characters (got {len(sku)})"
        )

    quantity = order.quantity
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_RANGE[0] <= quantity <= QUANTITY_RANGE[1]:
        errors.append(
            f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]} "
            f"(got {quantity})"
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
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)} "
            f"(got {priority!r})"
        )

    return errors


def split_bulk(order: Order) -> List[Order]:
    """Split an order over `max_quantity()` into orders that fit the limit.

    Pieces carry the original sku, region and priority; ids are the original
    id plus `-1`, `-2`, ... Every piece has max_quantity() units except the
    last, which holds the remainder, so total units are preserved. Returns
    `[order]` unchanged if the quantity is not an integer over the limit.
    Only quantity is fixed: pieces of an order with other invalid fields
    are still rejected by `validate_order`.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]
    pieces = []
    n = 0
    while quantity > 0:
        n += 1
        take = min(limit, quantity)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        quantity -= take
    return pieces
