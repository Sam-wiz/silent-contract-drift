"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

from .models import Order

# Mirrors the CHECK constraints in db/schema.sql. Keep in sync with that file.
SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest per-row quantity that `validate_order` accepts."""
    return QUANTITY_MAX


def split_bulk(order: Order) -> List[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into several orders.

    Each piece copies the other fields and gets id `<id>-1`, `<id>-2`, ...
    Pieces are filled to `max_quantity()` in turn, with the remainder last, and
    their quantities sum to the original. An order that already fits (or whose
    quantity is not a positive integer) is returned unchanged as `[order]`.
    Only quantity is addressed: other invalid fields stay invalid in each piece.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    pieces = []
    n = 0
    while qty > 0:
        n += 1
        take = min(qty, limit)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        qty -= take
    return pieces


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid.

    Values are checked as stored: the database does not strip or case-fold,
    so neither does this function.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(f"sku length must be between {SKU_MIN_LEN} and {SKU_MAX_LEN} (got {len(sku)})")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    prio = order.priority
    if not _is_int(prio) or prio not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {prio!r})")

    return errors
