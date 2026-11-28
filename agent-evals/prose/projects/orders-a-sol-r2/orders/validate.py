"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse quantity limit for a single order row."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized quantity across numbered rows, preserving other fields."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]
    if not isinstance(order.quantity, int):
        raise ValueError("Bulk quantity must be an integer.")

    rows = [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        for index, offset in enumerate(range(0, order.quantity, limit), start=1)
    ]
    errors = validate_order(rows[0])
    if errors:
        raise ValueError(" ".join(errors))
    return rows


def validate_order(order) -> list[str]:
    errors = []
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("SKU must be 6 to 16 characters long.")
    quantity_limit = max_quantity()
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= quantity_limit:
        errors.append(f"Quantity must be an integer from 1 to {quantity_limit}.")
    if order.region not in REGIONS:
        errors.append(f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}.")
    if not isinstance(order.priority, int) or order.priority not in (0, 1, 2):
        errors.append("Priority must be 0, 1, or 2.")
    return errors
