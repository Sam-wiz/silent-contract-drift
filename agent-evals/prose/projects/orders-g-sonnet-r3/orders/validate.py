"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

# Mirrors the CHECK constraints in db/schema.sql.
SKU_LEN = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (db/schema.sql)."""
    return QUANTITY_RANGE[1]


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into rows the database accepts.

    Each part keeps every field except ``id`` (suffixed ``-1``, ``-2``, ...) and
    ``quantity``; parts are filled to ``max_quantity()`` with the remainder last,
    and the quantities sum to the original. An order that already fits (or whose
    quantity is not an integer) is returned as ``[order]``, the same object.
    Other fields are not validated: run ``validate_order`` on each part.
    """
    qty = order.quantity
    limit = max_quantity()
    if not _is_int(qty) or qty <= limit:
        return [order]
    parts = []
    n = 1
    while qty > 0:
        chunk = min(qty, limit)
        parts.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        qty -= chunk
        n += 1
    return parts


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be a string")
    elif not SKU_LEN[0] <= len(sku) <= SKU_LEN[1]:
        errors.append(
            f"sku must be {SKU_LEN[0]} to {SKU_LEN[1]} characters long (got {len(sku)})"
        )

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_RANGE[0] <= qty <= QUANTITY_RANGE[1]:
        errors.append(
            f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]} (got {qty})"
        )

    if order.region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)} (got {order.region!r})"
        )

    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {order.priority!r})"
        )

    return errors
