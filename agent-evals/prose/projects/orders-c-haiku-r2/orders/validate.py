"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one column constraint in db/schema.sql. The schema is
the source of truth; if it changes, update this module to match.

Notes on exact parity:
- `id` has no constraint in the schema, so it is not checked here.
- SQLite's length() counts characters only up to the first NUL, so the sku
  length is measured the same way.
- Python type checks (str / int, not bool) are stricter than SQLite's type
  affinity, which would coerce values such as "5" or 5.0 for INTEGER columns.
  The Order model declares these fields as str and int, so such values are
  rejected rather than coerced.
"""

from dataclasses import replace

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but True/False are not integers here.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of human-readable error strings; empty when the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        # SQLite length() stops counting at the first NUL character.
        sku_len = len(sku.partition("\x00")[0])
        if not SKU_MIN_LEN <= sku_len <= SKU_MAX_LEN:
            errors.append(
                f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {sku_len}"
            )

    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized rows.

    The parts are filled greedily to the limit, so the last part carries the
    remainder. Parts get ids suffixed `-1`, `-2`, ...; sku, region, and priority
    are copied unchanged. An order that already fits (or whose quantity is not
    an integer above the limit) is returned as `[order]`, unmodified.

    The new ids are not checked against existing rows; a collision will fail
    at insert time because `id` is the primary key.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        part_quantity = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{index}", quantity=part_quantity))
        remaining -= part_quantity
        index += 1
    return parts
