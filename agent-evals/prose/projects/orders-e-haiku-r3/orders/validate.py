"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

# Mirrors db/schema.sql. If the schema changes, change these too.
SKU_MIN_LEN = 6  # length(sku) BETWEEN 6 AND 16
SKU_MAX_LEN = 16
QUANTITY_MIN = 1  # quantity BETWEEN 1 AND 250
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")  # region IN ('NA', 'EU', 'APAC', 'LATAM')
PRIORITIES = (0, 1, 2)  # priority IN (0, 1, 2)


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; True/False are not quantities.
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse DB."""
    return QUANTITY_MAX


def validate_order(order) -> list:
    """Return human-readable errors for `order`; an empty list means valid.

    `id` is not checked: the schema only makes it the primary key, so
    uniqueness is enforced by the database across orders, not per order.
    """
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append("quantity must be an integer")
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
        errors.append("priority must be an integer")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds max_quantity() into database-sized rows.

    Chunks are filled greedily to max_quantity(), with any remainder in the
    last row. Ids get suffixes -1, -2, ... and the quantities sum to the
    original. An order that already fits is returned as `[order]`, unchanged.

    Only the quantity limit is handled. Other fields are copied as-is, so a
    row can still fail validate_order for reasons unrelated to its size. A
    quantity that is not an integer is also returned unchanged for
    validate_order to report.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= QUANTITY_MAX:
        return [order]

    limit = max_quantity()
    full_rows, remainder = divmod(quantity, limit)
    chunks = [limit] * full_rows + ([remainder] if remainder else [])
    return [
        Order(
            id=f"{order.id}-{i}",
            sku=order.sku,
            quantity=chunk,
            region=order.region,
            priority=order.priority,
        )
        for i, chunk in enumerate(chunks, start=1)
    ]
