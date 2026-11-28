"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed on one order row."""
    return 250


def validate_order(order) -> list[str]:
    errors = []
    if order.sku is None or not 6 <= len(order.sku.partition("\0")[0]) <= 16:
        errors.append("SKU must be between 6 and 16 characters.")
    quantity_limit = max_quantity()
    if order.quantity is None or not 1 <= order.quantity <= quantity_limit:
        errors.append(f"Quantity must be between 1 and {quantity_limit}.")
    if order.region not in REGIONS:
        errors.append(f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}.")
    if order.priority not in (0, 1, 2):
        errors.append("Priority must be 0, 1, or 2.")
    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid rows, preserving its total quantity.

    Raise ValueError if an oversized order has other validation errors.
    """
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    first = replace(order, id=f"{order.id}-1", quantity=limit)
    errors = validate_order(first)
    if errors:
        raise ValueError(" ".join(errors))

    rows = [first]
    for number, offset in enumerate(range(limit, order.quantity, limit), start=2):
        rows.append(
            replace(order, id=f"{order.id}-{number}", quantity=min(limit, order.quantity - offset))
        )
    return rows
