"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row."""
    return 250


def split_bulk(order) -> list[Order]:
    """Split an over-limit order into rows within the per-row quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, limit)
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
    """Return one error for each value that violates the orders table checks.

    The schema declares ``id`` as a TEXT primary key (without an explicit
    NOT NULL constraint); the remaining NOT NULL and CHECK constraints are
    mirrored here.
    """
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    else:
        # SQLite's TEXT affinity converts ordinary scalar values to text
        # before evaluating length().
        sku_text = str(sku)
        if not 6 <= len(sku_text) <= 16:
            errors.append("sku must be 6 to 16 characters long")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    else:
        try:
            numeric_quantity = float(quantity)
        except (TypeError, ValueError, OverflowError):
            numeric_quantity = float("nan")
        if not 1 <= numeric_quantity <= max_quantity():
            errors.append(f"quantity must be between 1 and {max_quantity()}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif str(region) not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    else:
        try:
            numeric_priority = float(priority)
        except (TypeError, ValueError, OverflowError):
            numeric_priority = float("nan")
        if numeric_priority not in (0, 1, 2):
            errors.append("priority must be 0, 1, or 2")

    return errors
