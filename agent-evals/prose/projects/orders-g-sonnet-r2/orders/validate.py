"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

# Mirror db/schema.sql (source of truth, owned by the data team).
SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the database."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into rows the database accepts.

    Returns [order] unchanged if its quantity already fits (or is not an
    integer above the limit, in which case validate_order reports the problem).
    Otherwise returns copies with ids suffixed -1, -2, ...; every row carries
    max_quantity() except the last, which carries the remainder, and the
    quantities sum to the original. Other fields are copied as-is, so the
    pieces still need validating for any other problem.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]
    parts = []
    remaining = quantity
    n = 1
    while remaining > 0:
        take = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        remaining -= take
        n += 1
    return parts


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of error strings; empty means the order is valid.

    Mirrors the CHECK constraints in db/schema.sql:
      sku       NOT NULL, length 6..16
      quantity  NOT NULL, 1..250
      region    NOT NULL, one of NA / EU / APAC / LATAM
      priority  NOT NULL, one of 0 / 1 / 2 (default 0)
    """
    errors = []

    sku = order.sku
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be text")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters long (got {len(sku)})"
        )

    quantity = order.quantity
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {quantity})"
        )

    region = order.region
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {region!r})")

    priority = order.priority
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append("priority must be an integer")
    elif priority not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2 (got {priority})")

    return errors
