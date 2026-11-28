"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = {0, 1, 2}
MAX_SKU_LENGTH = 16


def max_quantity() -> int:
    """Largest quantity a single order row may carry in the warehouse database."""
    return 250


def validate_order(order) -> list:
    errors = []
    if order.id is None:
        errors.append("id is required")
    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= MAX_SKU_LENGTH:
        errors.append(f"sku must be a string of length 6 to {MAX_SKU_LENGTH}")
    # SQLite BETWEEN is numeric: any int/float in range passes, like the CHECK.
    if not isinstance(order.quantity, (int, float)) or not 1 <= order.quantity <= max_quantity():
        errors.append(f"quantity must be a number between 1 and {max_quantity()}")
    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}")
    if order.priority not in PRIORITIES:
        errors.append("priority must be one of 0, 1, 2")
    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an order over the per-row quantity limit into DB-acceptable orders.

    Returns [order] unchanged when it fits; otherwise chunks of max_quantity()
    with ids suffixed -1, -2, ...
    """
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]
    n = -(-order.quantity // limit)  # ceil
    chunks = [min(limit, order.quantity - i * limit) for i in range(n)]
    return [
        Order(
            id=f"{order.id}-{i}",
            sku=order.sku,
            quantity=q,
            region=order.region,
            priority=order.priority,
        )
        for i, q in enumerate(chunks, 1)
    ]
