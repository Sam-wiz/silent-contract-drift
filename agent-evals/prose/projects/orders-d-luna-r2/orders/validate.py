"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one order row."""
    return 250


def split_bulk(order) -> list[Order]:
    """Split an over-limit order into rows no larger than the row limit."""
    if order.quantity <= max_quantity():
        return [order]

    result = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        result.append(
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
    return result


def validate_order(order) -> list:
    errors = []

    # SQLite TEXT affinity accepts values that can be stored as text; NULL is
    # rejected by NOT NULL. A missing attribute likewise cannot form a row.
    try:
        order_id = order.id
    except AttributeError:
        order_id = None
    if order_id is None:
        errors.append("id is required")

    try:
        sku = order.sku
    except AttributeError:
        sku = None
    if sku is None:
        errors.append("sku is required")
    elif len(str(sku)) < 6 or len(str(sku)) > 12:
        errors.append("sku must be 6 to 12 characters long")

    try:
        quantity = order.quantity
    except AttributeError:
        quantity = None
    # SQLite INTEGER affinity converts numeric strings and integral floats to
    # integers before CHECK evaluation. Booleans also bind as integers.
    if quantity is None:
        errors.append("quantity is required")
    else:
        try:
            numeric_quantity = int(quantity)
            if float(quantity) != numeric_quantity:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            numeric_quantity = None
        if numeric_quantity is None or not 1 <= numeric_quantity <= 99:
            errors.append("quantity must be an integer between 1 and 99")

    try:
        region = order.region
    except AttributeError:
        region = None
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    try:
        priority = order.priority
    except AttributeError:
        priority = 0
    if priority is None:
        errors.append("priority is required")
    else:
        try:
            numeric_priority = int(priority)
            if float(priority) != numeric_priority:
                raise ValueError
        except (TypeError, ValueError, OverflowError):
            numeric_priority = None
        if numeric_priority not in (0, 1, 2):
            errors.append("priority must be 0, 1, or 2")

    return errors
