"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")  # every region db/schema.sql accepts
VALID_PRIORITIES = (0, 1, 2)
SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry (per db/schema.sql)."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int, but a boolean is not a quantity or priority.
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds `max_quantity()` into schema-valid rows.

    Returns `[order]` unchanged when the quantity already fits (or is not an
    integer, so there is nothing to split; validate_order reports those). Otherwise
    returns full rows of `max_quantity()` plus a remainder row, with ids suffixed
    `-1`, `-2`, ... and every other field copied from `order`. The caller's order
    is not modified.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    sizes = [limit] * (quantity // limit)
    if quantity % limit:
        sizes.append(quantity % limit)
    return [
        replace(order, id=f"{order.id}-{n}", quantity=size)
        for n, size in enumerate(sizes, start=1)
    ]


def validate_order(order) -> list:
    """Return human-readable error strings for `order`; empty if it is valid.

    Mirrors the CHECK and NOT NULL constraints in db/schema.sql:
      id        no constraint in the schema, so not checked here
      sku       NOT NULL, length 6..16 characters (no trimming or normalizing)
      quantity  NOT NULL, integer 1..250
      region    NOT NULL, one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive)
      priority  NOT NULL, one of 0, 1, 2
    """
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
    elif not _is_int(priority) or priority not in VALID_PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, VALID_PRIORITIES))}, got {priority!r}"
        )

    return errors
