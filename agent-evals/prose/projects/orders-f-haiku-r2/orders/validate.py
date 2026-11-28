"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Rules mirror the CHECK and NOT NULL constraints in db/schema.sql (revised
2026-09: longer SKUs, bulk quantity limit raised, LATAM region added):

- sku: text, 6 to 16 characters (SQL length(), i.e. Unicode code points).
  Not normalized; the database sees the raw value.
- quantity: integer, 1 to 250.
- region: exactly one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive).
- priority: integer, 0, 1 or 2.

Deliberate departures from SQLite's looser typing: SQLite would also store a
float such as 5.5 or a bool as a quantity, an integer as a SKU, and it does not
constrain id at all. This validator rejects non-text SKUs and non-integer
quantity/priority (bool included) because those are never valid orders.
"""

from dataclasses import replace

SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (schema CHECK upper bound)."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into accepted rows.

    Returns [order] itself if the quantity is not over the limit (including
    invalid values, which are left for validate_order to report). Otherwise
    returns new orders filled to max_quantity() with the remainder last; ids
    are the original id plus "-1", "-2", ... The input is not modified.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= QUANTITY_MAX:
        return [order]
    rows = []
    remaining = quantity
    part = 1
    while remaining > 0:
        chunk = min(remaining, QUANTITY_MAX)
        rows.append(replace(order, id=f"{order.id}-{part}", quantity=chunk))
        remaining -= chunk
        part += 1
    return rows


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable error strings; an empty list means the order is valid."""
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append(f"sku must be text, got {type(sku).__name__}")
    elif not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH} to {SKU_MAX_LENGTH} characters, got {len(sku)}"
        )

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {quantity!r}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = order.region
    if not (isinstance(region, str) and region in REGIONS):
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = order.priority
    if not (_is_int(priority) and priority in PRIORITIES):
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}"
        )

    return errors
