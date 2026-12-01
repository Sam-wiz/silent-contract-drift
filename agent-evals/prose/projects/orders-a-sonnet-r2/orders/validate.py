"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

# Each constant mirrors a CHECK in db/schema.sql (tests compare them to it).
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
MIN_SKU_LEN = 6
MAX_SKU_LEN = 16
MIN_QUANTITY = 1
MAX_QUANTITY = 250


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (per db/schema.sql)."""
    return MAX_QUANTITY


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into rows the database accepts.

    Each part is a copy of `order` with quantity at most MAX_QUANTITY and id
    `<id>-1`, `<id>-2`, ...; full-size parts come first and any remainder last,
    and the quantities sum to the original. An order that already fits is
    returned as `[order]` (the same object). Only a valid-typed over-limit
    quantity on a text id is split; anything else (including invalid orders)
    comes back unchanged for `validate_order` to report. Other fields are
    copied as-is, so they are not validated here.
    """
    qty = order.quantity
    if not _is_int(qty) or qty <= MAX_QUANTITY or not isinstance(order.id, str):
        return [order]
    parts = []
    remaining = qty
    n = 1
    while remaining > 0:
        chunk = min(remaining, MAX_QUANTITY)
        parts.append(replace(order, id=f"{order.id}-{n}", quantity=chunk))
        remaining -= chunk
        n += 1
    return parts


def validate_order(order) -> list:
    """Return a list of error strings; empty when the order is valid.

    Mirrors the CHECK constraints in db/schema.sql. Values are checked as
    given (no stripping or case folding), since the database sees them as-is.
    """
    errors = []

    if not isinstance(order.id, str):
        errors.append("id is required and must be text")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku is required and must be text")
    elif not MIN_SKU_LEN <= len(sku) <= MAX_SKU_LEN:
        errors.append(f"sku must be {MIN_SKU_LEN} to {MAX_SKU_LEN} characters long (got {len(sku)})")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity is required and must be an integer")
    elif not MIN_QUANTITY <= qty <= MAX_QUANTITY:
        errors.append(f"quantity must be between {MIN_QUANTITY} and {MAX_QUANTITY} (got {qty})")

    if not isinstance(order.region, str) or order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    if not _is_int(order.priority) or order.priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {order.priority!r})")

    return errors
