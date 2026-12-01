"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace
from typing import List

from .models import Order

SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest per-row quantity `validate_order` accepts."""
    return QUANTITY_MAX


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it.

    No normalization (stripping, upper-casing) is applied: the database checks
    the raw values, so we do too.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters long (got {len(sku)})"
        )

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    prio = order.priority
    if not _is_int(prio) or prio not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {prio!r})")

    return errors


def split_bulk(order: Order) -> List[Order]:
    """Split an over-limit order into orders whose quantities fit `max_quantity()`.

    Pieces are full-size (`max_quantity()` units) except possibly the last, and
    their ids are the original id suffixed `-1`, `-2`, ... Every other field is
    copied. An order that already fits (or whose quantity is not an int) is
    returned unchanged as `[order]`. Other invalid fields are not fixed, so
    still call `validate_order` on each piece.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    full, rest = divmod(qty, limit)
    sizes = [limit] * full + ([rest] if rest else [])
    return [
        replace(order, id=f"{order.id}-{i}", quantity=size)
        for i, size in enumerate(sizes, start=1)
    ]
