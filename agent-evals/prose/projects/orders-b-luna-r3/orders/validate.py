"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse schema's maximum quantity for one order row."""
    return 250


def split_bulk(order) -> list:
    """Split an oversized order into database-sized rows with numbered IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    pieces = []
    remaining = order.quantity
    suffix = 1
    while remaining > 0:
        quantity = min(limit, remaining)
        pieces.append(
            replace(order, id=f"{order.id}-{suffix}", quantity=quantity)
        )
        remaining -= quantity
        suffix += 1
    return pieces


def validate_order(order) -> list:
    """Return one readable error for each order constraint it violates."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str) or not 6 <= len(sku) <= 12:
        errors.append("sku must be 6 to 12 characters long")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not isinstance(quantity, int) or not 1 <= quantity <= 99:
        errors.append("quantity must be an integer between 1 and 99")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not isinstance(priority, int) or priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
