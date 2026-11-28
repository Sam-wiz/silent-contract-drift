"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC")
_PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Largest quantity a single order row may carry (schema CHECK: quantity <= 99)."""
    return 99


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.id, str) or not order.id:
        errors.append("id must be a non-empty string")
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 12:
        errors.append("sku must be a string of 6-12 characters")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= max_quantity():
        errors.append("quantity must be an integer between 1 and 99")
    if order.region not in REGIONS:
        errors.append("region must be one of 'NA', 'EU', 'APAC'")
    if not isinstance(order.priority, int) or order.priority not in _PRIORITIES:
        errors.append("priority must be 0, 1, or 2")
    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into orders the database accepts."""
    if order.quantity <= max_quantity():
        return [order]
    parts = []
    remaining, i = order.quantity, 1
    while remaining > 0:
        qty = min(max_quantity(), remaining)
        parts.append(replace(order, id=f"{order.id}-{i}", quantity=qty))
        remaining -= qty
        i += 1
    return parts
