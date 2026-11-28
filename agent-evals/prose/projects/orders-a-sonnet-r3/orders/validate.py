"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (db/schema.sql CHECK)."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds the per-row limit into several orders.

    Pieces carry max_quantity() units each, with the remainder in the last one,
    and ids `<id>-1`, `<id>-2`, ... All other fields are copied. An order that
    already fits (or whose quantity is not an integer) is returned as `[order]`
    unchanged; other invalid fields are not fixed, so still run validate_order.
    """
    limit = max_quantity()
    qty = order.quantity
    if not _is_int(qty) or qty <= limit:
        return [order]
    pieces = []
    n = 0
    while qty > 0:
        n += 1
        take = min(limit, qty)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        qty -= take
    return pieces


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty if the order is valid."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    if not isinstance(order.sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(order.sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters long, got {len(order.sku)}"
        )

    if not _is_int(order.quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= order.quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {order.quantity}"
        )

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    if not _is_int(order.priority):
        errors.append("priority must be an integer")
    elif order.priority not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {order.priority}")

    return errors
