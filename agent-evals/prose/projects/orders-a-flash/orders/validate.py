"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

from .models import Order

REGIONS = ("NA", "EU", "APAC")


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return 99


def validate_order(order: Order) -> list:
    errors = []
    if order.id is None:
        errors.append("id is required")
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 12:
        errors.append("sku must be a string of length 6-12")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= max_quantity():
        errors.append(f"quantity must be an integer between 1 and {max_quantity()}")
    if order.region not in REGIONS:
        errors.append("region must be one of NA, EU, APAC")
    if order.priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")
    return errors


def split_bulk(order: Order) -> list:
    """Split an order over the per-row quantity limit into DB-acceptable orders.

    Chunk ids are suffixed -1, -2, ...; returns [order] unchanged if it fits.
    """
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]
    chunks = []
    remaining = order.quantity
    i = 1
    while remaining > 0:
        qty = min(limit, remaining)
        chunks.append(replace(order, id=f"{order.id}-{i}", quantity=qty))
        remaining -= qty
        i += 1
    return chunks
