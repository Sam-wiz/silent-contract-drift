"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Constraints mirrored from db/schema.sql (the source of truth):
  sku       TEXT    NOT NULL, length(sku) BETWEEN 6 AND 16
  quantity  INTEGER NOT NULL, quantity BETWEEN 1 AND 250
  region    TEXT    NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')
  priority  INTEGER NOT NULL, priority IN (0, 1, 2)
id is TEXT PRIMARY KEY with no CHECK, so it is not checked here.

Type choices: the schema's type affinity would silently coerce some values
(e.g. a number sku), and Python bools are ints. Those are rejected here
because the Order dataclass declares these fields as str/int.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (schema CHECK)."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into several orders.

    Full chunks of max_quantity() come first, then the remainder. Ids get a
    `-1`, `-2`, ... suffix. An order that fits (or whose quantity is not a
    valid integer, so cannot be split safely) is returned unchanged as `[order]`.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    chunks = []
    remaining = quantity
    while remaining > 0:
        chunk = min(limit, remaining)
        chunks.append(chunk)
        remaining -= chunk
    return [
        Order(f"{order.id}-{i}", order.sku, chunk, order.region, order.priority)
        for i, chunk in enumerate(chunks, start=1)
    ]


def validate_order(order) -> list:
    """Return a list of human-readable errors; empty if the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
