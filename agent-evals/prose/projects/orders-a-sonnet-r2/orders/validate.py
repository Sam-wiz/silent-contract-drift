"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import dataclasses

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (db/schema.sql)."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid.

    Mirrors the CHECK constraints in db/schema.sql (no stripping or case
    folding: the database compares values exactly as given). `id` has no
    CHECK or NOT NULL in the schema, so it is not validated here.
    """
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be text")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters, got {len(sku)}")

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append("quantity is required and must be an integer")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}")

    if order.region not in REGIONS or not isinstance(order.region, str):
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {order.priority!r}")

    return errors


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into rows the DB accepts.

    Returns `[order]` unchanged when the quantity already fits (or is not a
    valid integer, which validate_order reports). Otherwise returns new orders
    with ids `<id>-1`, `<id>-2`, ..., each at most `max_quantity()` units,
    summing to the original quantity; other fields are copied. The input is
    not modified.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= QUANTITY_MAX:
        return [order]
    parts = []
    remaining = quantity
    n = 1
    while remaining > 0:
        chunk = min(QUANTITY_MAX, remaining)
        parts.append(dataclasses.replace(order, id=f"{order.id}-{n}", quantity=chunk))
        remaining -= chunk
        n += 1
    return parts
