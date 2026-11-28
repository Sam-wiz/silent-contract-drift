"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

REGIONS = ("NA", "EU", "APAC")


def max_quantity() -> int:
    """Return the largest quantity permitted for one database order row."""
    return 99


def split_bulk(order) -> list:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    chunks = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        chunks.append(
            Order(
                id=f"{order.id}-{part}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        part += 1
    return chunks


def validate_order(order) -> list:
    """Return the violations of the constraints declared in ``schema.sql``.

    SQLite's column affinity converts ordinary numeric values assigned to a
    TEXT column to text before evaluating its CHECK, so apply that conversion
    for ``sku`` and ``region`` as well.
    """
    errors = []

    # The schema has no NOT NULL constraint on id that SQLite enforces for a
    # TEXT PRIMARY KEY, so there is intentionally no id check here.
    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    else:
        sku = str(sku)
        if not 6 <= len(sku) <= 12:
            errors.append("sku must be between 6 and 12 characters")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not isinstance(quantity, (int, float)) or not 1 <= quantity <= 99:
        errors.append("quantity must be between 1 and 99")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif str(region) not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", 0)
    if priority is None:
        errors.append("priority is required")
    elif not isinstance(priority, (int, float)) or priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
