"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import math
from dataclasses import replace

from .models import Order

# Mirrors the CHECK constraints in db/schema.sql. Keep these in sync.
SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QTY_MIN = 1
QTY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse DB."""
    return QTY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into several orders.

    Each piece carries at most `max_quantity()` units, the pieces sum to the original
    quantity, and their ids are the original id suffixed with `-1`, `-2`, ...
    An order that already fits is returned as `[order]`, unchanged.
    """
    limit = max_quantity()
    if not _is_int(order.quantity) or order.quantity <= limit:
        return [order]

    count = math.ceil(order.quantity / limit)
    pieces = []
    remaining = order.quantity
    for i in range(1, count + 1):
        qty = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{i}", quantity=qty))
        remaining -= qty
    return pieces


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but True/False are not integers here.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return a list of human-readable error strings; empty if the order is valid."""
    errors = []

    order_id = getattr(order, "id", None)
    if not isinstance(order_id, str):
        errors.append(f"id must be a string, got {order_id!r}")

    sku = getattr(order, "sku", None)
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {sku!r}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, "
            f"got {len(sku)} ({sku!r})"
        )

    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {quantity!r}")
    elif not QTY_MIN <= quantity <= QTY_MAX:
        errors.append(f"quantity must be between {QTY_MIN} and {QTY_MAX}, got {quantity}")

    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}")

    return errors
