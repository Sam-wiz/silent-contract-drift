"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
MAX_QUANTITY = 250


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return MAX_QUANTITY


def validate_order(order) -> list:
    errors = []
    if not isinstance(order.id, str):
        errors.append("id must be a string")
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("sku must be a string of length 6-16")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= MAX_QUANTITY:
        errors.append(f"quantity must be an integer 1-{MAX_QUANTITY}")
    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")
    if order.priority not in PRIORITIES:
        errors.append("priority must be 0, 1 or 2")
    return errors


def split_bulk(order):
    """Split an order over the per-row quantity limit into orders the DB accepts.

    Returns ``[order]`` unchanged when its quantity already fits; otherwise
    returns chunks of at most ``max_quantity()`` with ids suffixed ``-1``,
    ``-2``, …
    """
    if order.quantity <= MAX_QUANTITY:
        return [order]
    parts = []
    remaining, i = order.quantity, 1
    while remaining > 0:
        qty = min(remaining, MAX_QUANTITY)
        parts.append(replace(order, id=f"{order.id}-{i}", quantity=qty))
        remaining -= qty
        i += 1
    return parts
