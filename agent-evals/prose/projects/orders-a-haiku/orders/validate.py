"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
MIN_SKU_LENGTH = 6
MAX_SKU_LENGTH = 16  # length(sku) BETWEEN 6 AND 16 in db/schema.sql
MIN_QUANTITY = 1
MAX_QUANTITY = 250  # quantity BETWEEN 1 AND 250 in db/schema.sql (raised 2026-09)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but it is not a warehouse quantity.
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized rows.

    Each piece carries at most max_quantity() units; the pieces sum to the original
    quantity and get ids suffixed "-1", "-2", ... Other fields are copied unchanged.
    An order that already fits (or whose quantity is not an integer above the limit)
    is returned unchanged as `[order]`.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= MAX_QUANTITY:
        return [order]

    pieces = []
    remaining = quantity
    while remaining > 0:
        chunk = min(remaining, MAX_QUANTITY)
        pieces.append(replace(order, id=f"{order.id}-{len(pieces) + 1}", quantity=chunk))
        remaining -= chunk
    return pieces


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid.

    Mirrors the constraints in db/schema.sql:
      id        TEXT PRIMARY KEY                  -> must be a string
      sku       TEXT NOT NULL, 6-16 characters    -> required string
      quantity  INTEGER NOT NULL, 1-250           -> required integer
      region    TEXT NOT NULL, NA/EU/APAC/LATAM   -> required, exact match (case-sensitive)
      priority  INTEGER NOT NULL DEFAULT 0, 0/1/2 -> required integer
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not MIN_SKU_LENGTH <= len(sku) <= MAX_SKU_LENGTH:
        errors.append(
            f"sku must be {MIN_SKU_LENGTH} to {MAX_SKU_LENGTH} characters, got {len(sku)}"
        )

    quantity = order.quantity
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {quantity!r}")
    elif not MIN_QUANTITY <= quantity <= MAX_QUANTITY:
        errors.append(
            f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY}, got {quantity}"
        )

    region = order.region
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = order.priority
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority) or priority not in PRIORITIES:
        errors.append(f"priority must be 0, 1 or 2, got {priority!r}")

    return errors
