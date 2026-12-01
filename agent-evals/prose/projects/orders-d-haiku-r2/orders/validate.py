"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse DB."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; the database has no boolean type.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid.

    Mirrors the CHECK constraints in db/schema.sql. `id` has no constraint
    in the schema, so it is not checked here.
    """
    errors = []

    sku = getattr(order, "sku", None)
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors


def split_bulk(order: Order) -> List[Order]:
    """Split `order` into orders that each fit the per-row quantity limit.

    An order whose quantity is within `max_quantity()` (or is not an integer,
    so it cannot be split) is returned unchanged as `[order]`. Otherwise the
    quantity is divided into as many full-size rows as needed, with the
    remainder in the last row, and the pieces get ids `<id>-1`, `<id>-2`, ....
    The pieces keep the original sku, region and priority; their quantities
    sum to the original quantity. Other fields are not validated here.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    pieces = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return pieces
