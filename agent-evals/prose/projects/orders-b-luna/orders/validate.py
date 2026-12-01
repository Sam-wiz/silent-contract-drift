"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed by the warehouse schema."""
    return 250


def split_bulk(order) -> list[Order]:
    """Split an over-limit order into rows no larger than the schema limit."""
    if order.quantity <= max_quantity():
        return [order]

    remaining = order.quantity
    parts = []
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(
            Order(
                id=f"{order.id}-{part_number}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        part_number += 1
    return parts


def validate_order(order) -> list:
    """Return constraint violations for an order, matching the SQL schema."""
    errors = []

    # SQLite's length(TEXT) counts Unicode code points and rejects NULL via
    # NOT NULL. The model normally supplies strings, but treating a missing or
    # non-string value as invalid keeps this function safe for app input too.
    sku = getattr(order, "sku", None)
    if not isinstance(sku, str) or not 6 <= len(sku) <= 16:
        errors.append("sku must be between 6 and 16 characters")

    quantity = getattr(order, "quantity", None)
    # INTEGER affinity converts numeric strings and integral reals, while a
    # real such as 1.5 is also valid under the schema's range CHECK.
    try:
        quantity_number = float(quantity)
    except (TypeError, ValueError, OverflowError):
        quantity_number = None
    if quantity_number is None or not 1 <= quantity_number <= max_quantity():
        errors.append(f"quantity must be between 1 and {max_quantity()}")

    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", None)
    try:
        priority_number = float(priority)
    except (TypeError, ValueError, OverflowError):
        priority_number = None
    if priority_number not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
