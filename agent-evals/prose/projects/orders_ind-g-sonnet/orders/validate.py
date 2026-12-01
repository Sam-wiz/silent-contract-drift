"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the per-row quantity limit enforced by validate_order (and the schema)."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are checked as-is
    (no stripping or case folding), since the database does not normalize.
    """
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = order.region
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = order.priority
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {priority!r}")

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into several orders within the limit.

    Pieces carry the same sku, region and priority, with ids `<id>-1`,
    `<id>-2`, ... and quantities that sum to the original (full pieces of
    max_quantity() first, then the remainder). An order that already fits, or
    whose quantity isn't an integer, is returned unchanged as `[order]`; only
    the quantity is addressed, so other invalid fields stay invalid.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]
    pieces = []
    remaining = quantity
    n = 1
    while remaining > 0:
        qty = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=qty))
        remaining -= qty
        n += 1
    return pieces
