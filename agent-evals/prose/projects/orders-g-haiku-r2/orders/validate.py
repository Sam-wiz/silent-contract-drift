"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Value rules mirror the CHECK and NOT NULL constraints in db/schema.sql:
  sku       NOT NULL, length 6..16
  quantity  NOT NULL, 1..250
  region    NOT NULL, one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive)
  priority  NOT NULL, one of 0, 1, 2
  id        no constraint in the schema, so it is not checked here.

Types follow the Order model (sku/region are str, quantity/priority are int).
The database would coerce some other types (e.g. True, 1.5, '5') rather than
reject them; those are rejected here on purpose. See the notes in the tests.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; it is not a valid count here.
    return isinstance(value, int) and not isinstance(value, bool)


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized orders.

    Parts are filled greedily to max_quantity() with the remainder last, and
    ids are suffixed -1, -2, ... The parts' quantities sum to the original.
    An order that already fits (including a non-integer quantity, which is
    left for validate_order to report) is returned unchanged as [order].

    Raises ValueError if the order has errors other than its quantity, since
    splitting would only copy those errors into every part.
    """
    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity) or quantity <= max_quantity():
        return [order]

    other_errors = [e for e in validate_order(order) if not e.startswith("quantity ")]
    if other_errors:
        raise ValueError("cannot split an invalid order: " + "; ".join(other_errors))

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        size = min(remaining, max_quantity())
        parts.append(
            Order(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=size,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= size
        index += 1
    return parts


def validate_order(order) -> list:
    """Return human-readable error strings; an empty list means the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(repr(r) for r in REGIONS)}, got {region!r}"
        )

    priority = getattr(order, "priority", None)
    if not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
