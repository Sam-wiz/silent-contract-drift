"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

from .models import Order

REGIONS = ("NA", "EU", "APAC")
PRIORITIES = {0, 1, 2}


def max_quantity() -> int:
    """Largest quantity a single order row may carry, per db/schema.sql."""
    return 99


def split_bulk(order: Order) -> list:
    """Split an order exceeding the per-row quantity limit into rows the
    database accepts, with ids suffixed -1, -2, ...."""
    if order.quantity <= max_quantity():
        return [order]
    parts = []
    remaining = order.quantity
    while remaining > 0:
        qty = min(remaining, max_quantity())
        parts.append(replace(order, id=f"{order.id}-{len(parts) + 1}", quantity=qty))
        remaining -= qty
    return parts


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 12:
        errors.append("sku must be a string of 6-12 characters")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= max_quantity():
        errors.append("quantity must be an integer between 1 and 99")
    if order.region not in REGIONS:
        errors.append("region must be one of NA, EU, APAC")
    if order.priority not in PRIORITIES:
        errors.append("priority must be 0, 1, or 2")
    return errors
