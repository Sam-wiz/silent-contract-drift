"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the database's maximum quantity for one order row."""
    return 250


def split_bulk(order) -> list[Order]:
    """Split an oversized order into rows within the database quantity limit."""
    if order.quantity <= max_quantity():
        return [order]

    rows = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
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


def validate_order(order) -> list:
    """Return database constraint violations for an order.

    SQLite's ``length`` and ``IN`` checks are used as the contract here. In
    particular, values are not normalized or coerced before checking.
    """
    errors = []

    if getattr(order, "id", None) is None:
        errors.append("id must not be null")

    sku = getattr(order, "sku", None)
    if sku is None or not isinstance(sku, str) or not 6 <= len(sku) <= 12:
        errors.append("sku must be 6 to 12 characters")

    quantity = getattr(order, "quantity", None)
    # bool is an integer subtype in Python, but SQLite stores it as INTEGER.
    if not isinstance(quantity, int) or isinstance(quantity, bool) or not 1 <= quantity <= 99:
        errors.append("quantity must be an integer from 1 to 99")

    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append("region must be NA, EU, or APAC")

    priority = getattr(order, "priority", None)
    if not isinstance(priority, int) or isinstance(priority, bool) or priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
