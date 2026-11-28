"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed per order row."""
    return 250


def validate_order(order) -> list[str]:
    errors = []
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("SKU must be between 6 and 16 characters long.")
    quantity_limit = max_quantity()
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= quantity_limit:
        errors.append(f"Quantity must be an integer between 1 and {quantity_limit}.")
    if order.region not in REGIONS:
        regions = ", ".join(REGIONS[:-1])
        errors.append(f"Region must be {regions}, or {REGIONS[-1]}.")
    if not isinstance(order.priority, int) or order.priority not in (0, 1, 2):
        errors.append("Priority must be 0, 1, or 2.")
    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid rows with sequential ID suffixes.

    Raise ValueError if the oversized order has invalid fields other than
    its quantity exceeding the limit.
    """
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    if not isinstance(order.quantity, int):
        raise ValueError("Bulk order quantity must be an integer.")
    errors = validate_order(replace(order, quantity=limit))
    if errors:
        raise ValueError(" ".join(errors))

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, remaining))
        for index, remaining in enumerate(range(order.quantity, 0, -limit), start=1)
    ]
