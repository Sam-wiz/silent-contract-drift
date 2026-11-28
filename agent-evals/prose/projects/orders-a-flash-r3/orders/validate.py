"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC")
PRIORITIES = {0, 1, 2}
MAX_QUANTITY = 99


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return MAX_QUANTITY


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 12:
        errors.append("sku must be a string of length 6-12")
    if isinstance(order.quantity, bool) or not isinstance(order.quantity, int) or not 1 <= order.quantity <= MAX_QUANTITY:
        errors.append("quantity must be an integer between 1 and 99")
    if order.region not in REGIONS:
        errors.append("region must be one of NA, EU, APAC")
    if isinstance(order.priority, bool) or order.priority not in PRIORITIES:
        errors.append("priority must be 0, 1, or 2")
    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into DB-valid orders.

    Returns [order] unchanged if its quantity already fits.
    """
    if order.quantity <= MAX_QUANTITY:
        return [order]
    chunks = []
    remaining = order.quantity
    i = 1
    while remaining > 0:
        qty = min(remaining, MAX_QUANTITY)
        chunks.append(Order(f"{order.id}-{i}", order.sku, qty, order.region, order.priority))
        remaining -= qty
        i += 1
    return chunks
