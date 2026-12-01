"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row."""
    return 250


def split_bulk(order):
    """Split an oversized order into rows within the database quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    pieces = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=quantity))
        remaining -= quantity
        index += 1
    return pieces


def validate_order(order) -> list:
    """Return errors for values rejected by the orders table's CHECKs."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    else:
        # SQLite applies TEXT affinity before evaluating length(). Numeric
        # values therefore become text; blobs keep their byte length.
        if isinstance(sku, bytes):
            sku_length = len(sku)
        else:
            sku_text = str(sku)
            # SQLite length(TEXT) stops at the first NUL character.
            sku_length = len(sku_text.split("\0", 1)[0])
        if not 6 <= sku_length <= 16:
            errors.append("sku must be between 6 and 16 characters")

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    else:
        # INTEGER affinity converts numeric strings and integral floats, while
        # SQLite's range CHECK also accepts in-range non-integral numbers.
        try:
            numeric_quantity = float(quantity)
        except (TypeError, ValueError, OverflowError):
            numeric_quantity = None
        if numeric_quantity is None or not 1 <= numeric_quantity <= max_quantity():
            errors.append(f"quantity must be between 1 and {max_quantity()}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    else:
        # TEXT affinity turns numeric inputs into their textual form.
        if str(region) not in REGIONS:
            errors.append(f"region must be one of {', '.join(REGIONS)}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    else:
        try:
            numeric_priority = float(priority)
        except (TypeError, ValueError, OverflowError):
            numeric_priority = None
        if numeric_priority not in (0, 1, 2):
            errors.append("priority must be 0, 1, or 2")

    return errors
