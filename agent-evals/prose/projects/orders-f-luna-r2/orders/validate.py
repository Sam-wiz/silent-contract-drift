"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one order row."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows no larger than the database limit."""
    if order.quantity <= max_quantity():
        return [order]

    split_orders = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        split_orders.append(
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
    return split_orders


def validate_order(order) -> list:
    """Return errors for values rejected by the orders table constraints."""
    errors = []

    # SQLite applies TEXT affinity before evaluating the SKU and region
    # constraints, so values bound as numbers are checked as their text form.
    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not 6 <= len(str(sku)) <= 16:
        errors.append("sku must be between 6 and 16 characters")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    else:
        # INTEGER affinity converts numeric strings and whole-number floats;
        # SQLite's CHECK still accepts an in-range fractional REAL value.
        try:
            numeric_quantity = float(quantity)
        except (TypeError, ValueError, OverflowError):
            numeric_quantity = None
        if numeric_quantity is None or not 1 <= numeric_quantity <= max_quantity():
            errors.append(f"quantity must be between 1 and {max_quantity()}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif str(region) not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", 0)
    try:
        numeric_priority = float(priority)
    except (TypeError, ValueError, OverflowError):
        numeric_priority = None
    if numeric_priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
