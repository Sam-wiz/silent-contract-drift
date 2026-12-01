"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace
from typing import List

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
MIN_QUANTITY = 1
MAX_QUANTITY = 250  # CHECK (quantity BETWEEN 1 AND 250) in db/schema.sql


def max_quantity() -> int:
    """Largest quantity a single order row may carry (per db/schema.sql)."""
    return MAX_QUANTITY


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty if the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. No normalisation is
    applied (the database stores values as given), so e.g. a SKU padded with
    spaces counts the spaces toward its length.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be a string")
    elif not 6 <= len(sku) <= 16:
        errors.append(f"sku must be 6-16 characters (got {len(sku)})")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not MIN_QUANTITY <= qty <= MAX_QUANTITY:
        errors.append(f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY} (got {qty})")

    if order.region not in REGIONS or not isinstance(order.region, str):
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    prio = order.priority
    if not _is_int(prio) or prio not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {prio!r})")

    return errors


def split_bulk(order) -> List:
    """Split an order over the per-row quantity limit into several orders.

    Each piece carries at most max_quantity() units, keeps every other field,
    and gets the id suffixed -1, -2, ... in order; quantities sum to the
    original. An order that already fits (or whose quantity is not a positive
    integer, which splitting cannot fix) is returned as [order] unchanged.
    """
    qty = order.quantity
    if not _is_int(qty) or qty <= MAX_QUANTITY:
        return [order]
    pieces = []
    n = 0
    while qty > 0:
        n += 1
        take = min(qty, MAX_QUANTITY)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        qty -= take
    return pieces
