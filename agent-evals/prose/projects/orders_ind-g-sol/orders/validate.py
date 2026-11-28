"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse quantity limit for a single order row."""
    return 250


def validate_order(order: Order) -> list[str]:
    errors = []
    quantity_limit = max_quantity()
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("SKU must be between 6 and 16 characters long.")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= quantity_limit:
        errors.append(f"Quantity must be an integer between 1 and {quantity_limit}.")
    if order.region not in REGIONS:
        errors.append(f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}.")
    if not isinstance(order.priority, int) or order.priority not in (0, 1, 2):
        errors.append("Priority must be 0, 1, or 2.")
    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order, raising ValueError if its parts would be invalid."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]
    if not isinstance(order.quantity, int):
        raise ValueError("Bulk quantity must be an integer.")

    first = replace(order, id=f"{order.id}-1", quantity=limit)
    errors = validate_order(first)
    if errors:
        raise ValueError(" ".join(errors))

    return [first] + [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, remaining))
        for index, remaining in enumerate(range(order.quantity - limit, 0, -limit), start=2)
    ]
