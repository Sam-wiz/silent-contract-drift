"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row by the schema."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows within the database quantity limit."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(replace(order, id=f"{order.id}-{part_number}", quantity=quantity))
        remaining -= quantity
        part_number += 1
    return parts


def validate_order(order) -> list:
    """Return errors for values rejected by the orders table constraints.

    SQLite's TEXT affinity converts non-text values to text before checking
    ``length``/``IN`` constraints. INTEGER affinity accepts integral numeric
    values (including values such as ``1.0``) and rejects fractional values.
    Mirror those conversions here so validation agrees with insertion.
    """
    errors = []

    def sqlite_text(value):
        if isinstance(value, str):
            return value
        if value is None:
            return None
        if isinstance(value, (int, float)):
            return str(value)
        return str(value)

    def sqlite_integer(value):
        """Approximate SQLite INTEGER affinity for supported Python values."""
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value) if value.is_integer() else None
        if isinstance(value, str):
            try:
                number = float(value.strip())
            except ValueError:
                return None
            if number.is_integer():
                return int(number)
        return None

    sku = sqlite_text(getattr(order, "sku", None))
    if sku is None:
        errors.append("sku is required")
    elif not 6 <= len(sku) <= 16:
        errors.append("sku must be between 6 and 16 characters")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif (converted_quantity := sqlite_integer(quantity)) is None or not 1 <= converted_quantity <= max_quantity():
        errors.append(f"quantity must be an integer between 1 and {max_quantity()}")

    region = sqlite_text(getattr(order, "region", None))
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", 0)
    if priority is None:
        errors.append("priority is required")
    elif (converted_priority := sqlite_integer(priority)) is None or converted_priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors
