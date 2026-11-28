"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

SKU_LENGTH = (6, 16)
QUANTITY_RANGE = (1, 250)
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def max_quantity() -> int:
    """Return the per-row quantity limit enforced by validate_order."""
    return QUANTITY_RANGE[1]


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it."""
    errors = []

    if not isinstance(order.id, str):
        errors.append("id must be a string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_LENGTH[0] <= len(sku) <= SKU_LENGTH[1]:
        errors.append(f"sku must be {SKU_LENGTH[0]} to {SKU_LENGTH[1]} characters, got {len(sku)}")

    qty = order.quantity
    if not _is_int(qty):
        errors.append("quantity must be an integer")
    elif not QUANTITY_RANGE[0] <= qty <= QUANTITY_RANGE[1]:
        errors.append(f"quantity must be between {QUANTITY_RANGE[0]} and {QUANTITY_RANGE[1]}, got {qty}")

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {order.region!r}")

    pr = order.priority
    if not _is_int(pr):
        errors.append("priority must be an integer")
    elif pr not in PRIORITIES:
        errors.append(f"priority must be one of 0, 1, 2, got {pr}")

    return errors


def split_bulk(order) -> list:
    """Split an order over max_quantity() into valid orders with ids id-1, id-2, ...

    Pieces carry max_quantity() units each, plus a smaller final piece for the
    remainder. Returns [order] unchanged if its quantity already fits. Raises
    ValueError if the order is invalid for any reason other than being too
    large, since splitting could not make it acceptable.
    """
    limit = max_quantity()
    if not _is_int(order.quantity) or order.quantity <= limit:
        return [order]
    errors = validate_order(replace(order, quantity=limit))
    if errors:
        raise ValueError("cannot split an invalid order: " + "; ".join(errors))
    full, rest = divmod(order.quantity, limit)
    sizes = [limit] * full + ([rest] if rest else [])
    return [replace(order, id=f"{order.id}-{i}", quantity=q) for i, q in enumerate(sizes, 1)]
