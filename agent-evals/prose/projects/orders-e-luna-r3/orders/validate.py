"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one database order row."""
    return 250


def split_bulk(order):
    """Split an over-limit order into rows no larger than ``max_quantity``.

    The final row carries any remainder; generated IDs use ``-1``, ``-2``,
    and so on. Orders that already fit are returned unchanged in a list.
    """
    if order.quantity <= max_quantity():
        return [order]

    chunks = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        chunks.append(replace(order, id=f"{order.id}-{index}", quantity=quantity))
        remaining -= quantity
        index += 1
    return chunks


def validate_order(order) -> list:
    """Return schema constraint violations for an order.

    SQLite's INTEGER affinity still accepts integer-valued REALs for INTEGER
    columns, so those are valid for quantity and priority as well.
    """
    errors = []

    if order.id is None:
        errors.append("id is required")
    if order.sku is None:
        errors.append("sku is required")
    elif not 6 <= len(_sqlite_text(order.sku)) <= 12:
        errors.append("sku length must be between 6 and 12")

    quantity = _sqlite_numeric(order.quantity)
    if quantity is None:
        errors.append("quantity must be numeric")
    elif not 1 <= quantity <= 99:
        errors.append("quantity must be between 1 and 99")

    if order.region is None:
        errors.append("region is required")
    elif _sqlite_text(order.region) not in REGIONS:
        errors.append("region must be NA, EU, or APAC")

    priority = _sqlite_numeric(order.priority)
    if priority is None:
        errors.append("priority must be numeric")
    elif priority not in (0, 1, 2):
        errors.append("priority must be 0, 1, or 2")

    return errors


def _sqlite_text(value):
    # SQLite TEXT affinity converts numeric values to their textual form.
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _sqlite_numeric(value):
    # INTEGER affinity accepts numeric strings and leaves in-range fractional
    # REALs as REALs; the CHECK expressions only constrain their values.
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            return float(value.strip()) if any(c in value for c in ".eE") else int(value.strip())
        except ValueError:
            return None
    return None
