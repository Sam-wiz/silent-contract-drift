"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

from .models import Order

# Mirrors the CHECK constraints in db/schema.sql (the source of truth).
SKU_LENGTH = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (db/schema.sql)."""
    return QUANTITY_RANGE[1]


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are checked as
    given (no stripping or case folding), because the database sees them
    as given.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    if not isinstance(order.sku, str):
        errors.append("sku must be a string")
    elif not SKU_LENGTH[0] <= len(order.sku) <= SKU_LENGTH[1]:
        errors.append(f"sku length must be between {SKU_LENGTH[0]} and {SKU_LENGTH[1]} (got {len(order.sku)})")

    if not isinstance(order.quantity, int):
        errors.append("quantity must be an integer")
    elif not QUANTITY_RANGE[0] <= order.quantity <= QUANTITY_RANGE[1]:
        errors.append(f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]} (got {order.quantity})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    if not isinstance(order.priority, int):
        errors.append("priority must be an integer")
    elif order.priority not in PRIORITIES:
        errors.append(f"priority must be 0, 1 or 2 (got {order.priority})")

    return errors


def split_bulk(order: Order) -> List[Order]:
    """Split an order over the per-row quantity limit into rows the database accepts.

    Each piece carries at most ``max_quantity()`` units, and the pieces sum to the
    original quantity. Ids are suffixed ``-1``, ``-2``, ... and every other field
    is copied. An order that already fits (or whose quantity is not a positive
    integer, which is a validation matter) is returned as ``[order]`` unchanged.
    """
    limit = max_quantity()
    quantity = order.quantity
    if not isinstance(quantity, int) or quantity <= limit:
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
