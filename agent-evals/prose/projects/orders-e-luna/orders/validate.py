"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one warehouse order row."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into database-sized rows with numbered IDs.

    Orders at or below the row limit are returned as a one-item list without
    copying or modifying the original order.
    """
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
    """Return constraint errors for an order, matching the SQLite schema.

    SQLite's INTEGER affinity accepts integer-valued REAL values for INTEGER
    columns, and its TEXT affinity converts other non-NULL values to text.
    Account for those coercions here so validation agrees with an INSERT.
    """
    errors = []

    def sqlite_text(value):
        # NULL remains NULL, which violates NOT NULL. Other values in a TEXT
        # affinity column are converted to their SQLite text representation.
        if value is None:
            return None
        if isinstance(value, bool):
            return "1" if value else "0"
        return str(value)

    sku = sqlite_text(getattr(order, "sku", None))
    if sku is None:
        errors.append("sku must not be NULL")
    elif not 6 <= len(sku) <= 16:
        errors.append("sku length must be between 6 and 16")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity must not be NULL")
    elif isinstance(quantity, bool):
        quantity = int(quantity)
    elif isinstance(quantity, int):
        pass
    elif isinstance(quantity, float) and quantity.is_integer():
        quantity = int(quantity)
    elif isinstance(quantity, str):
        # SQLite INTEGER affinity converts numeric strings when lossless.
        try:
            numeric = float(quantity.strip())
            if not numeric.is_integer():
                raise ValueError
            quantity = int(numeric)
        except (ValueError, OverflowError):
            quantity = None
    else:
        quantity = None
    if quantity is not None and not 1 <= quantity <= max_quantity():
        errors.append(f"quantity must be between 1 and {max_quantity()}")
    elif quantity is None and getattr(order, "quantity", None) is not None:
        errors.append(f"quantity must be an integer between 1 and {max_quantity()}")

    region = sqlite_text(getattr(order, "region", None))
    if region is None:
        errors.append("region must not be NULL")
    elif region not in REGIONS:
        errors.append(f"region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}")

    priority = getattr(order, "priority", 0)
    if priority is None:
        errors.append("priority must not be NULL")
    elif isinstance(priority, bool):
        priority = int(priority)
    elif isinstance(priority, int):
        pass
    elif isinstance(priority, float) and priority.is_integer():
        priority = int(priority)
    elif isinstance(priority, str):
        try:
            numeric = float(priority.strip())
            if not numeric.is_integer():
                raise ValueError
            priority = int(numeric)
        except (ValueError, OverflowError):
            priority = None
    else:
        priority = None
    if priority is not None and priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")
    elif priority is None and getattr(order, "priority", 0) is not None:
        errors.append("priority must be an integer in (0, 1, 2)")

    return errors
