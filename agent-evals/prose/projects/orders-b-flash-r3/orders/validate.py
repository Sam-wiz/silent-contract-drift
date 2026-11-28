"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC")
PRIORITIES = {0, 1, 2}
MAX_QUANTITY = 99


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return MAX_QUANTITY


def validate_order(order) -> list:
    errors = []
    if not 6 <= len(order.sku) <= 12:
        errors.append("sku length must be between 6 and 12")
    if not 1 <= order.quantity <= MAX_QUANTITY:
        errors.append(f"quantity must be between 1 and {MAX_QUANTITY}")
    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")
    if order.priority not in PRIORITIES:
        errors.append("priority must be 0, 1, or 2")
    return errors


def split_bulk(order) -> list:
    """Split an order over MAX_QUANTITY into rows the database accepts.

    Returns [order] unchanged when it already fits; otherwise chunks of
    MAX_QUANTITY with ids suffixed -1, -2, ...
    """
    if order.quantity <= MAX_QUANTITY:
        return [order]
    chunks = [
        min(MAX_QUANTITY, order.quantity - i * MAX_QUANTITY)
        for i in range(-(-order.quantity // MAX_QUANTITY))
    ]
    return [
        replace(order, id=f"{order.id}-{i}", quantity=qty)
        for i, qty in enumerate(chunks, start=1)
    ]
