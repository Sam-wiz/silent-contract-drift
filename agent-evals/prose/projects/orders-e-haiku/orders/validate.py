"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16
MIN_QUANTITY = 1
_MAX_QUANTITY = 250  # quantity BETWEEN 1 AND 250 in db/schema.sql


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry in the warehouse DB."""
    return _MAX_QUANTITY


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; reject it so True is not a quantity.
    return isinstance(value, int) and not isinstance(value, bool)


def _sql_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters up to the first NUL.
    return len(text.split("\x00", 1)[0])


def split_bulk(order: Order) -> List[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into rows the DB accepts.

    Pieces are filled to the limit, with a smaller remainder last, and get ids
    suffixed `-1`, `-2`, and so on. Every other field is copied unchanged. An
    order that already fits, or whose quantity is not an integer above the
    limit, is returned as `[order]` so `validate_order` can report it.
    """
    if not _is_int(order.quantity) or order.quantity <= max_quantity():
        return [order]

    limit = max_quantity()
    remaining = order.quantity
    pieces = []
    while remaining > 0:
        size = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{len(pieces) + 1}", quantity=size))
        remaining -= size
    return pieces


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    # sku: TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16)
    if order.sku is None:
        errors.append("sku is required")
    elif not isinstance(order.sku, str):
        errors.append("sku must be a string")
    elif not MIN_SKU_LENGTH <= _sql_length(order.sku) <= MAX_SKU_LENGTH:
        errors.append(
            f"sku must be {MIN_SKU_LENGTH} to {MAX_SKU_LENGTH} characters, "
            f"got {_sql_length(order.sku)}"
        )

    # quantity: INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250)
    if order.quantity is None:
        errors.append("quantity is required")
    elif not _is_int(order.quantity):
        errors.append("quantity must be an integer")
    elif not MIN_QUANTITY <= order.quantity <= max_quantity():
        errors.append(
            f"quantity must be between {MIN_QUANTITY} and {max_quantity()}, got {order.quantity}"
        )

    # region: TEXT NOT NULL CHECK (region IN ('NA', 'EU', 'APAC', 'LATAM')) -- case-sensitive
    if order.region is None:
        errors.append("region is required")
    elif order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    # priority: INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
    if order.priority is None:
        errors.append("priority is required")
    elif not _is_int(order.priority):
        errors.append("priority must be an integer")
    elif order.priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {order.priority}")

    return errors
