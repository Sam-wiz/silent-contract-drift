"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The schema's CHECK clauses are the contract:
  sku       length(sku) BETWEEN 6 AND 16, NOT NULL
  quantity  quantity BETWEEN 1 AND 250, NOT NULL
  region    region IN ('NA', 'EU', 'APAC', 'LATAM'), NOT NULL (case-sensitive, no trimming)
  priority  priority IN (0, 1, 2), NOT NULL
  id        no constraint in the schema, so it is not checked here.

Types: the values must have the Python types the Order model declares
(str for sku/region, int for quantity/priority; bool is rejected). SQLite's
type affinity would silently coerce some other types (for example '5' or 5.5
for quantity); those are rejected here on purpose, since the app should not
store them.
"""

from .models import Order

SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry (schema CHECK)."""
    return QUANTITY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into database-sized rows.

    Each piece takes the full limit except the last, which takes the remainder.
    Pieces get ids `<id>-1`, `<id>-2`, ... and keep sku, region and priority.
    An order that fits (or whose quantity is not an integer above the limit) is
    returned as a one-element list containing the same object, unchanged; other
    problems are left for `validate_order` to report.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    pieces = []
    remaining = quantity
    number = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(
            Order(
                id=f"{order.id}-{number}",
                sku=order.sku,
                quantity=chunk,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= chunk
        number += 1
    return pieces


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN <= len(sku) <= SKU_MAX:
        errors.append(
            f"sku must be {SKU_MIN} to {SKU_MAX} characters, got {len(sku)} ({sku!r})"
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
    elif not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)} (exact case), got {region!r}"
        )

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors
