"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from .models import Order

MAX_SKU_LENGTH = 16
MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = {0, 1, 2}


def max_quantity() -> int:
    """Largest quantity a single order row may carry."""
    return MAX_QUANTITY


def validate_order(order) -> list:
    errors = []
    sku = getattr(order, "sku", None)
    if not isinstance(sku, str) or not 6 <= len(sku) <= MAX_SKU_LENGTH:
        errors.append(f"sku must be 6-{MAX_SKU_LENGTH} characters, got {sku!r}")
    qty = getattr(order, "quantity", None)
    if not isinstance(qty, int) or isinstance(qty, bool) or not 1 <= qty <= MAX_QUANTITY:
        errors.append(f"quantity must be an integer 1-{MAX_QUANTITY}, got {qty!r}")
    region = getattr(order, "region", None)
    if region not in REGIONS:
        errors.append(f"region must be one of {sorted(REGIONS)}, got {region!r}")
    priority = getattr(order, "priority", 0)
    if priority not in PRIORITIES:
        errors.append(f"priority must be one of {sorted(PRIORITIES)}, got {priority!r}")
    return errors


def split_bulk(order: Order) -> list:
    """Split an order over the per-row quantity limit into db-acceptable orders."""
    if order.quantity <= MAX_QUANTITY:
        return [order]
    return [
        Order(
            id=f"{order.id}-{i}",
            sku=order.sku,
            quantity=min(chunk, MAX_QUANTITY),
            region=order.region,
            priority=order.priority,
        )
        for i, chunk in enumerate(range(order.quantity, 0, -MAX_QUANTITY), 1)
    ]
