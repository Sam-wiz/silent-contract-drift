"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Largest quantity a single order row may carry in the warehouse database."""
    return MAX_QUANTITY


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into orders the DB accepts."""
    if order.quantity <= MAX_QUANTITY:
        return [order]
    parts = []
    remaining = order.quantity
    n = 0
    while remaining > 0:
        n += 1
        qty = min(remaining, MAX_QUANTITY)
        remaining -= qty
        parts.append(Order(f"{order.id}-{n}", order.sku, qty, order.region, order.priority))
    return parts


def validate_order(order) -> list:
    errors = []
    sku = getattr(order, "sku", None)
    if not isinstance(sku, str) or not 6 <= len(sku) <= 16:
        errors.append("sku must be a string of length 6 to 16")
    quantity = getattr(order, "quantity", None)
    if not isinstance(quantity, int) or not 1 <= quantity <= MAX_QUANTITY:
        errors.append("quantity must be an integer between 1 and 250")
    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")
    priority = getattr(order, "priority", 0)
    if not isinstance(priority, int) or priority not in (0, 1, 2):
        errors.append("priority must be one of 0, 1, 2")
    return errors
