"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def validate_order(order) -> list:
    """Return constraint violations for an order, matching the SQL schema."""
    errors = []

    # SQLite TEXT length counts Unicode code points, as Python len does.
    order_id = getattr(order, "id", None)
    if order_id is None:
        errors.append("id is required")

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not 6 <= len(sku) <= 16:
        errors.append("sku length must be between 6 and 16")

    quantity = getattr(order, "quantity", None)
    # SQLite INTEGER affinity stores booleans/whole numeric values as integers.
    if quantity is None:
        errors.append("quantity is required")
    elif not isinstance(quantity, (int, float)) or isinstance(quantity, bool) or int(quantity) != quantity:
        errors.append("quantity must be an integer")
    elif not 1 <= quantity <= 250:
        errors.append("quantity must be between 1 and 250")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", 0)
    if priority is None:
        errors.append("priority is required")
    elif not isinstance(priority, (int, float)) or isinstance(priority, bool) or int(priority) != priority:
        errors.append("priority must be an integer")
    elif priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors


def max_quantity() -> int:
    """Return the maximum quantity allowed for one database order row."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows no larger than the database limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        rows.append(
            Order(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        index += 1
    return rows
