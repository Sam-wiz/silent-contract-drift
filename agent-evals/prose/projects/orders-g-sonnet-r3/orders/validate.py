"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return QUANTITY_MAX


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(f"sku length must be between {SKU_MIN_LEN} and {SKU_MAX_LEN} (got {len(sku)})")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    pri = order.priority
    if not _is_int(pri) or pri not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {pri!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into several orders.

    Pieces carry at most max_quantity() units each, sum to the original
    quantity, and have ids suffixed -1, -2, ... Returns [order] unchanged if
    the quantity is not an integer above the limit. Other fields are copied
    as is, so the pieces are valid only if the original was otherwise valid.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    pieces = []
    n = 1
    while qty > 0:
        take = min(limit, qty)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        qty -= take
        n += 1
    return pieces
