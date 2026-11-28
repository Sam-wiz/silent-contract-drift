"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the CHECKs and NOT NULL constraints in db/schema.sql (as of its
2026-09 revision):
  sku       NOT NULL, length(sku) BETWEEN 6 AND 16
  quantity  NOT NULL, BETWEEN 1 AND 250
  region    NOT NULL, IN ('NA', 'EU', 'APAC', 'LATAM')
  priority  NOT NULL DEFAULT 0, IN (0, 1, 2)
The id column has no CHECK beyond its primary key (uniqueness is a
database concern, not a per-order one), so it is not checked here.

If the schema changes, update the constants below; the differential test in
tests/test_smoke.py fails until they agree with the database.

Deliberate choices where the app is stricter than SQLite's type affinity:
  - sku must be a str; quantity and priority must be int (not bool, not float).
    SQLite would coerce some of these (e.g. '5' into an INTEGER column), but
    the Order model declares these types, so anything else is rejected.
  - sku is measured as-is: no stripping or case folding, matching the schema.
"""

MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16
MIN_QUANTITY = 1
MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity one order row may carry (the schema's upper CHECK bound)."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized rows.

    Each piece takes max_quantity() units except the last, which takes the
    remainder. Pieces get ids suffixed -1, -2, ... and copy the sku, region and
    priority. An order that already fits (or whose quantity is not an integer
    that exceeds the limit) is returned as a one-item list, unchanged.

    Only the quantity is split. Other fields are copied as-is, so run
    validate_order on the pieces to check them.
    """
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity) or quantity <= max_quantity():
        return [order]

    limit = max_quantity()
    pieces = []
    remaining = quantity
    index = 1
    while remaining > 0:
        take = min(limit, remaining)
        pieces.append(
            type(order)(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=take,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= take
        index += 1
    return pieces


def validate_order(order) -> list:
    """Return human-readable error strings; an empty list means the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be text, got {type(sku).__name__}")
    elif not MIN_SKU_LENGTH <= len(sku) <= MAX_SKU_LENGTH:
        errors.append(
            f"sku must be {MIN_SKU_LENGTH} to {MAX_SKU_LENGTH} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not MIN_QUANTITY <= quantity <= max_quantity():
        errors.append(f"quantity must be between {MIN_QUANTITY} and {max_quantity()}, got {quantity}")

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority must not be null")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {priority}")

    return errors
