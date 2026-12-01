"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Rules mirror the CHECK/NOT NULL constraints in db/schema.sql:
  sku       NOT NULL, length 6..16 characters
  quantity  NOT NULL, integer 1..250
  region    NOT NULL, one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive)
  priority  NOT NULL, one of 0, 1, 2

The database coerces types (SQLite type affinity), so it would also take a
float quantity like 5.5, a string "5", or an integer sku. Those are rejected
here on purpose: the app requires the Python types the schema is meant to
hold. `id` is only a primary key in the schema, so it is not checked here.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value):
    # bool is a subclass of int, but True/False are not valid quantities or priorities.
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (the schema CHECK upper bound)."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into orders the database accepts.

    Chunks are filled to max_quantity() in order, with the remainder last, and
    get ids suffixed "-1", "-2", ... The chunk quantities sum to the original.
    An order that already fits is returned unchanged as a one-item list.
    Raises ValueError if the over-limit quantity is not an integer.
    """
    quantity = order.quantity
    limit = max_quantity()
    if quantity <= limit:
        return [order]
    if not _is_int(quantity):
        raise ValueError(f"cannot split non-integer quantity {quantity!r}")

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(
            Order(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=chunk,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= chunk
        index += 1
    return parts


def validate_order(order) -> list:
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
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {region!r}"
        )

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
