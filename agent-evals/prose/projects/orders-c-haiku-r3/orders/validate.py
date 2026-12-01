"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one column definition in db/schema.sql. Values are
checked against the declared Python types of `Order`; a value of the wrong
type is rejected, because the database's type coercion (e.g. '5' -> 5) is not
something the app should rely on.
"""

from dataclasses import replace
from typing import List

from .models import Order

SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def split_bulk(order: Order) -> List[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into several orders.

    Each part carries at most `max_quantity()` units, the parts sum to the
    original quantity, and their ids are the original id suffixed `-1`, `-2`, ...
    Other fields are copied unchanged. An order that already fits (or whose
    quantity is not an integer, which validation reports) is returned as
    `[order]`, the same object.
    """
    if not _is_int(order.quantity) or order.quantity <= max_quantity():
        return [order]
    parts = []
    remaining = order.quantity
    limit = max_quantity()
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{len(parts) + 1}", quantity=chunk))
        remaining -= chunk
    return parts


def _sql_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters up to the first NUL byte.
    return len(text.split("\x00", 1)[0])


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but it is not an integer order value.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    errors = []

    # id TEXT PRIMARY KEY
    if not isinstance(order.id, str):
        errors.append(f"id must be a string, got {order.id!r}")

    # sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16)
    if not isinstance(order.sku, str):
        errors.append(f"sku must be a string, got {order.sku!r}")
    elif not SKU_MIN_LENGTH <= _sql_length(order.sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters long, "
            f"got {len(order.sku)}"
        )

    # quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250)
    if not _is_int(order.quantity):
        errors.append(f"quantity must be an integer, got {order.quantity!r}")
    elif not QUANTITY_MIN <= order.quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, "
            f"got {order.quantity}"
        )

    # region TEXT NOT NULL CHECK (region IN ('NA', 'EU', 'APAC', 'LATAM'))
    if not isinstance(order.region, str):
        errors.append(f"region must be a string, got {order.region!r}")
    elif order.region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {order.region!r}"
        )

    # priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
    if not _is_int(order.priority):
        errors.append(f"priority must be an integer, got {order.priority!r}")
    elif order.priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, "
            f"got {order.priority}"
        )

    return errors
