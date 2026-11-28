"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
from dataclasses import replace

SKU_MIN_LEN, SKU_MAX_LEN = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Largest quantity a single order row may carry (upper bound of the
    quantity CHECK in db/schema.sql)."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order over the per-row quantity limit into several orders.

    Each piece carries at most max_quantity() units, the pieces sum to the
    original quantity, and ids are suffixed -1, -2, ... in order. Other fields
    are copied as is. An order that already fits (or whose quantity is not an
    int, which validate_order reports) is returned unchanged as [order].
    """
    qty = order.quantity
    limit = max_quantity()
    if not isinstance(qty, int) or qty <= limit:
        return [order]
    pieces = []
    n = 1
    while qty > 0:
        take = min(qty, limit)
        pieces.append(replace(order, id=f"{order.id}-{n}", quantity=take))
        qty -= take
        n += 1
    return pieces


def validate_order(order) -> list:
    """Return a list of error strings; empty means the database would accept it.

    Mirrors the CHECK constraints in db/schema.sql. The sku is checked as given
    (the database sees it unnormalized).
    """
    errors = []

    if not isinstance(order.id, str) or order.id == "":
        errors.append("id must be a non-empty string")

    sku = order.sku
    if not isinstance(sku, str):
        errors.append("sku must be a string")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku length must be between {SKU_MIN_LEN} and {SKU_MAX_LEN} "
            f"characters (got {len(sku)})"
        )

    qty = order.quantity
    if not isinstance(qty, int):
        errors.append("quantity must be an integer")
    elif not QUANTITY_MIN <= qty <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX} (got {qty})"
        )

    if order.region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)} (got {order.region!r})")

    prio = order.priority
    if not isinstance(prio, int) or prio not in PRIORITIES:
        errors.append(f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {prio!r})")

    return errors
