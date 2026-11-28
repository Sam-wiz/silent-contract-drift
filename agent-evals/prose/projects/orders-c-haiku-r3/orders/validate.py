"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one column constraint in db/schema.sql. `id` has no
CHECK in the schema (its uniqueness is a table-level PRIMARY KEY rule that a
single order cannot be checked against), so it is not validated here.

Deliberate type strictness: the schema is SQLite, which would coerce some
values (e.g. True, 5.0, 123456 for sku). The Order model declares these fields
as str/int, so values of the wrong Python type are reported as errors rather
than silently coerced.
"""

from dataclasses import replace

SKU_MIN_LENGTH = 6  # schema: length(sku) BETWEEN 6 AND 16
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1  # schema: quantity BETWEEN 1 AND 250
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")  # schema: region IN ('NA', 'EU', 'APAC', 'LATAM')
PRIORITIES = (0, 1, 2)  # schema: priority IN (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds `max_quantity()` into accepted orders.

    Chunks are filled to the limit in order, with any remainder last, so 600
    becomes 250, 250, 100. Pieces get ids suffixed `-1`, `-2`, and so on. An
    order that already fits (or whose quantity is not an integer, which
    validate_order reports) is returned as `[order]` unchanged.

    Raises ValueError if the order has problems other than its quantity, since
    the pieces would fail the database too.
    """
    limit = max_quantity()
    quantity = order.quantity
    if not _is_integer(quantity) or quantity <= limit:
        return [order]

    # The pieces share every other field, so check those using a fitting quantity.
    other_errors = validate_order(replace(order, quantity=QUANTITY_MIN))
    if other_errors:
        raise ValueError(f"cannot split order {order.id}: {'; '.join(other_errors)}")

    pieces = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return pieces


def _is_integer(value) -> bool:
    # bool is a subclass of int in Python; a boolean is not an integer here.
    return isinstance(value, int) and not isinstance(value, bool)


def _sqlite_length(text: str) -> int:
    # SQLite's length() on text counts characters up to the first NUL byte.
    return len(text.split("\x00", 1)[0])


def _check_text(name, value, errors):
    if value is None:
        errors.append(f"{name} is required")
        return False
    if not isinstance(value, str):
        errors.append(f"{name} must be text, got {type(value).__name__}")
        return False
    return True


def _check_integer(name, value, errors):
    if value is None:
        errors.append(f"{name} is required")
        return False
    if not _is_integer(value):
        errors.append(f"{name} must be an integer, got {type(value).__name__}")
        return False
    return True


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid."""
    errors = []

    if _check_text("sku", order.sku, errors):
        length = _sqlite_length(order.sku)
        if not SKU_MIN_LENGTH <= length <= SKU_MAX_LENGTH:
            errors.append(
                f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters, got {length}"
            )

    if _check_integer("quantity", order.quantity, errors):
        if not QUANTITY_MIN <= order.quantity <= QUANTITY_MAX:
            errors.append(
                f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {order.quantity}"
            )

    if _check_text("region", order.region, errors):
        if order.region not in REGIONS:
            errors.append(
                f"region must be one of {', '.join(REGIONS)}, got {order.region!r}"
            )

    if _check_integer("priority", order.priority, errors):
        if order.priority not in PRIORITIES:
            errors.append(
                f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {order.priority}"
            )

    return errors
