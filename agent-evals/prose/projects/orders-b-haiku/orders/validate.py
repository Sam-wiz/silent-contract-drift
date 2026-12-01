"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule mirrors one column constraint in db/schema.sql. The schema is owned
by the data team; if it changes, change these rules to match. The `id` column
is not checked here: its only constraint is PRIMARY KEY, which is a uniqueness
rule across rows and cannot be decided from one order.

Deliberate choices where the app is stricter than SQLite's type affinity:
  - sku must be a str (SQLite would silently coerce an int to text).
  - quantity and priority must be int, not bool or float (SQLite would accept
    True as 1, and would keep 2.5 as REAL in an INTEGER column).
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; a True quantity is a bug, not a number.
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def split_bulk(order: Order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized orders.

    Parts take the full limit until the remainder, and get ids suffixed -1, -2, ….
    An order that already fits (or whose quantity is not a valid int above the
    limit) is returned unchanged as a one-element list, so validate_order can
    report any problem. Other fields are copied to every part.
    """
    limit = max_quantity()
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(Order(f"{order.id}-{index}", order.sku, chunk, order.region, order.priority))
        remaining -= chunk
        index += 1
    return parts


def validate_order(order) -> list:
    """Return a list of human-readable error strings; empty if the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        # SQLite's length() on TEXT counts characters up to the first NUL.
        n = len(sku.split("\x00", 1)[0])
        if not SKU_MIN_LEN <= n <= SKU_MAX_LEN:
            errors.append(
                f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {n}"
            )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {quantity!r}")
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
        errors.append(f"priority must be an integer, got {priority!r}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors
