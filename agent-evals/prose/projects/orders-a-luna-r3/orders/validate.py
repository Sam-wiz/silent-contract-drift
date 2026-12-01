"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

REGIONS = ("NA", "EU", "APAC")


def max_quantity() -> int:
    """Return the maximum quantity allowed on a single order row."""
    return 99


def split_bulk(order):
    """Split an over-limit order into rows no larger than the database limit."""
    if order.quantity <= max_quantity():
        return [order]

    from .models import Order

    remaining = order.quantity
    parts = []
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(Order(
            id=f"{order.id}-{index}",
            sku=order.sku,
            quantity=quantity,
            region=order.region,
            priority=order.priority,
        ))
        remaining -= quantity
        index += 1
    return parts


def validate_order(order) -> list:
    """Return constraint violations for an order, matching ``db/schema.sql``.

    SQLite applies TEXT affinity to ``sku`` and ``region`` and INTEGER
    affinity to ``quantity`` and ``priority`` before evaluating the checks.
    The small coercion helpers below cover the corresponding Python values.
    """
    errors = []

    def value(name):
        # getattr's default allows callers to validate incomplete order-like
        # objects and report the same NOT NULL violation as the database.
        return getattr(order, name, None)

    sku = value("sku")
    if sku is None:
        errors.append("sku is required")
    else:
        sku_text = str(sku)
        if not 6 <= len(sku_text) <= 12:
            errors.append("sku must be between 6 and 12 characters")

    quantity = value("quantity")
    if quantity is None:
        errors.append("quantity is required")
    else:
        try:
            quantity_number = float(quantity)
        except (TypeError, ValueError, OverflowError):
            quantity_number = float("nan")
        if not 1 <= quantity_number <= 99:
            errors.append("quantity must be between 1 and 99")

    region = value("region")
    if region is None:
        errors.append("region is required")
    elif str(region) not in REGIONS:
        errors.append("region must be NA, EU, or APAC")

    priority = value("priority")
    # Order's dataclass default is 0; a missing attribute behaves like the
    # database column default when an order-like object is supplied.
    if priority is None:
        errors.append("priority is required")
    else:
        try:
            priority_number = float(priority)
        except (TypeError, ValueError, OverflowError):
            priority_number = float("nan")
        if priority_number not in (0, 1, 2):
            errors.append("priority must be 0, 1, or 2")

    return errors
