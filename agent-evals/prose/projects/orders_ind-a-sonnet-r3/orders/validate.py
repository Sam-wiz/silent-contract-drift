"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

# Mirrors the CHECK constraints in db/schema.sql. Keep in sync with it.
SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest per-row quantity that ``validate_order`` accepts."""
    return QUANTITY_MAX


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters long (got {len(sku)})"
        )

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})")

    if not isinstance(order.region, str) or order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    prio = order.priority
    if not _is_int(prio) or prio not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {prio!r})")

    return errors


def split_bulk(order) -> list:
    """Split an order over ``max_quantity()`` into orders of at most that size.

    Pieces get ids ``<id>-1``, ``<id>-2``, ... and keep every other field;
    quantities are full-size chunks plus a remainder, summing to the original.
    An order that already fits (or has a non-integer quantity or non-string
    id, which cannot be split meaningfully) is returned as ``[order]``.
    Only quantity is addressed: other invalid fields stay invalid, so run
    ``validate_order`` on the pieces.
    """
    qty = order.quantity
    if not _is_int(qty) or not isinstance(order.id, str) or qty <= QUANTITY_MAX:
        return [order]
    pieces = []
    remaining, n = qty, 1
    while remaining > 0:
        chunk = min(QUANTITY_MAX, remaining)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        remaining -= chunk
        n += 1
    return pieces
