"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC")
PRIORITIES = {0, 1, 2}
MAX_QUANTITY = 99


def max_quantity() -> int:
    """Largest quantity a single order row may carry (db/schema.sql CHECK)."""
    return MAX_QUANTITY


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    errors = []
    if getattr(order, "id", None) is None:
        errors.append("id is required")
    sku = getattr(order, "sku", None)
    if sku is None or not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not 6 <= len(sku) <= 12:
        errors.append("sku must be 6-12 characters")
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append("quantity must be an integer")
    elif not 1 <= quantity <= MAX_QUANTITY:
        errors.append(f"quantity must be between 1 and {MAX_QUANTITY}")
    if getattr(order, "region", None) not in REGIONS:
        errors.append("region must be one of NA, EU, APAC")
    priority = getattr(order, "priority", 0)
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append("priority must be one of 0, 1, 2")
    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an order over the per-row quantity limit into DB-acceptable orders.

    Returned orders share the original fields with ids suffixed -1, -2, ...;
    an order that already fits is returned unchanged in a single-element list.
    """
    if order.quantity <= MAX_QUANTITY:
        return [order]
    return [
        Order(
            id=f"{order.id}-{i}",
            sku=order.sku,
            quantity=min(MAX_QUANTITY, order.quantity - (i - 1) * MAX_QUANTITY),
            region=order.region,
            priority=order.priority,
        )
        for i in range(1, -(-order.quantity // MAX_QUANTITY) + 1)
    ]
