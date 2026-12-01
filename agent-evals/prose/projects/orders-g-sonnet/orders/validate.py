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


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return QUANTITY_MAX


def split_bulk(order: Order) -> List[Order]:
    """Split an over-limit order into rows the database accepts.

    Quantity is cut into chunks of at most max_quantity() (the last chunk
    takes the remainder); every other field is copied. Chunk ids are the
    original id plus "-1", "-2", ... Returns [order] unchanged when the
    quantity already fits, or is not a positive integer (nothing sensible to
    split; validate_order reports it). Other fields are not validated here.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    chunks = []
    remaining = qty
    while remaining > 0:
        chunks.append(min(limit, remaining))
        remaining -= chunks[-1]
    return [
        replace(order, id=f"{order.id}-{i}", quantity=q)
        for i, q in enumerate(chunks, start=1)
    ]


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are checked as-is
    (no stripping or case-folding), since the database sees them as-is.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters long (got {len(sku)})")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})")

    if not isinstance(order.region, str) or order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    # priority has a DB default of 0, but it is NOT NULL: None is rejected.
    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {order.priority!r})")

    return errors
