"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace
from typing import List

# Mirrors the CHECK constraints in db/schema.sql. Keep in sync with it.
SKU_LEN = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest per-row quantity that validate_order accepts."""
    return QUANTITY_RANGE[1]


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_LEN[0] <= len(sku) <= SKU_LEN[1]:
        errors.append(
            f"sku must be {SKU_LEN[0]}-{SKU_LEN[1]} characters long (got {len(sku)})"
        )

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_RANGE[0] <= quantity <= QUANTITY_RANGE[1]:
        errors.append(
            f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]} (got {quantity})"
        )

    # Exact, case-sensitive match, as the SQL IN list is.
    if not isinstance(order.region, str) or order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    priority = order.priority
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {priority!r})"
        )

    return errors


def split_bulk(order) -> List:
    """Split an over-limit order into orders whose quantity fits max_quantity().

    Pieces keep every other field and get ids suffixed -1, -2, ...; their
    quantities sum to the original. An order that is not an integer above the
    limit is returned unchanged as [order]. Other invalid fields are not fixed.
    """
    limit = max_quantity()
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= limit:
        return [order]
    pieces = []
    n = 1
    while quantity > 0:
        chunk = min(limit, quantity)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        quantity -= chunk
        n += 1
    return pieces
