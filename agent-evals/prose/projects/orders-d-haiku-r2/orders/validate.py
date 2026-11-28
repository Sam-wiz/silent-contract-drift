"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Every rule here mirrors a constraint in db/schema.sql. If the schema changes,
change this file and the tests in tests/test_smoke.py together.

Deliberate choices where the app is stricter than raw SQLite:

- Booleans are rejected for integer fields. SQLite would store True as 1.
- Floats are rejected for quantity and priority, even integral ones like 5.0.
  SQLite's INTEGER affinity would keep 5.5 as a REAL and the BETWEEN check
  would still pass.
- Non-string values are rejected for text fields, even though SQLite's TEXT
  affinity would convert numbers to text before checking.

`id` has no constraint beyond PRIMARY KEY in the schema, so it is not checked
here. Uniqueness is a database concern, not a per-order one.
"""

from .models import Order

# Limits as in db/schema.sql (revised 2026-09).
SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
PRIORITY_DEFAULT = 0  # schema: priority ... DEFAULT 0, applies only when omitted


def max_quantity() -> int:
    """Return the largest `quantity` a single order row may carry in the warehouse DB."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _sqlite_text_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters up to the first NUL byte.
    return len(text.split("\x00", 1)[0])


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    # sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16)
    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    else:
        length = _sqlite_text_length(sku)
        if not SKU_MIN_LENGTH <= length <= SKU_MAX_LENGTH:
            errors.append(
                f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters, got {length}"
            )

    # quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250)
    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    # region TEXT NOT NULL CHECK (region IN ('NA', 'EU', 'APAC', 'LATAM'))
    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str):
        errors.append("region must be a string")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    # priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
    # An omitted priority takes the column default; an explicit None is NULL and fails.
    priority = getattr(order, "priority", PRIORITY_DEFAULT)
    if priority is None:
        errors.append("priority must not be null")
    elif not _is_int(priority):
        errors.append("priority must be an integer")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds `max_quantity()` into accepted rows.

    The result has pieces of `max_quantity()` units each, with a final remainder
    piece if needed. Ids are the original id with `-1`, `-2`, ... appended. The
    quantities add up to the original quantity, and every other field is copied.

    An order that fits (or has a non-integer or non-positive quantity, which
    `validate_order` rejects on its own) is returned as `[order]`, unchanged.

    Raises ValueError if the order's other fields are invalid, since each piece
    would fail for the same reason.
    """
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity) or quantity <= QUANTITY_MAX:
        return [order]

    order_id = getattr(order, "id", "")
    sku = getattr(order, "sku", None)
    region = getattr(order, "region", None)
    priority = getattr(order, "priority", PRIORITY_DEFAULT)

    # Check the other fields with a quantity that is known to be valid.
    probe_errors = validate_order(Order(order_id, sku, 1, region, priority))
    if probe_errors:
        raise ValueError(f"cannot split order {order_id!r}: " + "; ".join(probe_errors))

    full, remainder = divmod(quantity, QUANTITY_MAX)
    sizes = [QUANTITY_MAX] * full + ([remainder] if remainder else [])
    return [
        Order(f"{order_id}-{index}", sku, size, region, priority)
        for index, size in enumerate(sizes, start=1)
    ]
