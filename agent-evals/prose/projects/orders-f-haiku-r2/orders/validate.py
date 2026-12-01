"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the constraints in db/schema.sql (as of 2026-09):
  id        no constraint (any value is accepted by the table)
  sku       NOT NULL, length(sku) BETWEEN 6 AND 16
  quantity  NOT NULL, quantity BETWEEN 1 AND 250
  region    NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')
  priority  NOT NULL, priority IN (0, 1, 2)

Deliberate departures from SQLite's coercion, so the app never stores values
the warehouse would keep with the wrong meaning:
  - sku and region must be str (SQLite would store an int SKU as text).
  - quantity and priority must be int, not bool (SQLite stores True as 1),
    and not float or str (SQLite stores 2.5 as REAL and "5" as 5).
  - sku length counts characters before the first NUL, as SQLite's length() does.
"""

from dataclasses import replace

_SKU_MIN_LENGTH = 6
_SKU_MAX_LENGTH = 16
_QUANTITY_MIN = 1
_QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
_PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (db/schema.sql)."""
    return _QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of human-readable errors; empty if the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        length = len(sku.split("\x00", 1)[0])
        if not _SKU_MIN_LENGTH <= length <= _SKU_MAX_LENGTH:
            errors.append(
                f"sku must be {_SKU_MIN_LENGTH} to {_SKU_MAX_LENGTH} characters, got {length}"
            )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {quantity!r}")
    elif not _QUANTITY_MIN <= quantity <= max_quantity():
        errors.append(
            f"quantity must be between {_QUANTITY_MIN} and {max_quantity()}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority) or priority not in _PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {priority!r}")

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into rows the database accepts.

    Returns [order] unchanged when the quantity is an int within the limit, or is not
    an int at all (validate_order reports those). Otherwise returns full-size parts
    plus a remainder, ids suffixed -1, -2, ...; the parts sum to the original quantity.
    Other fields, including priority, are copied from the original. Parts are not
    validated; run validate_order on them.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        take = min(remaining, limit)
        parts.append(replace(order, id=f"{order.id}-{index}", quantity=take))
        remaining -= take
        index += 1
    return parts
