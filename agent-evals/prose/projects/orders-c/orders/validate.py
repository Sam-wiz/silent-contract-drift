"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Largest quantity a single order row may carry in the warehouse database."""
    return 250


def split_bulk(order) -> list:
    """Split an order over max_quantity() into rows the database accepts.

    Returns [order] unchanged if it already fits; otherwise orders with
    ids suffixed -1, -2, ... each carrying at most max_quantity() units.
    """
    if order.quantity <= max_quantity():
        return [order]
    remaining = order.quantity
    parts = []
    i = 0
    while remaining > 0:
        i += 1
        qty = min(remaining, max_quantity())
        parts.append(Order(id=f"{order.id}-{i}", sku=order.sku, quantity=qty,
                           region=order.region, priority=order.priority))
        remaining -= qty
    return parts


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("sku must be a string of length 6-16")
    if isinstance(order.quantity, bool) or not isinstance(order.quantity, (int, float)) or not 1 <= order.quantity <= max_quantity():
        errors.append(f"quantity must be a number between 1 and {max_quantity()}")
    if order.region not in REGIONS:
        errors.append("region must be one of NA, EU, APAC, LATAM")
    if isinstance(order.priority, bool) or order.priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")
    return errors
