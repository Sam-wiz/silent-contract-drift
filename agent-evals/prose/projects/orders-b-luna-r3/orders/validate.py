"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import math
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one warehouse order row."""
    return 250


def split_bulk(order):
    """Split an oversized order into rows no larger than ``max_quantity()``."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(
            replace(
                order,
                id=f"{order.id}-{part_number}",
                quantity=quantity,
            )
        )
        remaining -= quantity
        part_number += 1
    return parts


def _sqlite_text(value):
    """Approximate SQLite TEXT affinity for values accepted by Python callers."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return str(value)
        return str(value)
    return None


def _sqlite_number(value):
    """Apply the useful numeric conversions made by SQLite INTEGER affinity."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            number = float(value.strip())
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def validate_order(order) -> list:
    errors = []

    # id is a TEXT PRIMARY KEY. In SQLite's rowid tables that declaration
    # does not itself reject NULL, and there is no CHECK on its contents.
    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    else:
        text = _sqlite_text(sku)
        if isinstance(sku, bytes):
            length = len(sku)
        elif text is not None:
            # SQLite length(TEXT) counts characters before the first NUL.
            length = len(text.split("\x00", 1)[0])
        else:
            length = 0
        if not 6 <= length <= 16:
            errors.append("sku must be between 6 and 16 characters")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    else:
        number = _sqlite_number(quantity)
        if number is None or not 1 <= number <= max_quantity():
            errors.append(f"quantity must be between 1 and {max_quantity()}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif _sqlite_text(region) not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", 0)
    if priority is None:
        errors.append("priority is required")
    else:
        number = _sqlite_number(priority)
        if number is None or number not in (0, 1, 2):
            errors.append("priority must be 0, 1, or 2")

    return errors
