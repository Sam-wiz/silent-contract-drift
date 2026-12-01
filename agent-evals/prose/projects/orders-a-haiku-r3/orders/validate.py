"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one column constraint in db/schema.sql:

- id: TEXT PRIMARY KEY. No per-row constraint; uniqueness needs the table
  and is not checked here.
- sku: NOT NULL, length(sku) BETWEEN 6 AND 16.
- quantity: NOT NULL, quantity BETWEEN 1 AND 250.
- region: NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM'). Case-sensitive.
- priority: NOT NULL, priority IN (0, 1, 2).

Deliberate departures from the raw SQLite behaviour, where the database is
looser than the Order model: non-string sku, bool/float quantity or priority
are rejected here even though SQLite would coerce or store some of them. A
fractional quantity such as 5.5 passes the database's BETWEEN check, so the
database alone is not a complete guard for it.
"""

SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)

from .models import Order

_MISSING = object()


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _field(order, name):
    return getattr(order, name, _MISSING)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (db/schema.sql)."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into rows that fit.

    Chunks are max_quantity() long, with a smaller remainder last. Ids get
    a ``-1``, ``-2``, ... suffix. The quantities of the returned orders sum to
    the original. An order that already fits, or whose quantity is not an
    integer, is returned unchanged in a one-element list so that
    validate_order can report any problem.
    """
    limit = max_quantity()
    quantity = _field(order, "quantity")
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(
            Order(
                id=f"{order.id}-{len(parts) + 1}",
                sku=order.sku,
                quantity=chunk,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= chunk
    return parts


def validate_order(order) -> list:
    """Return a list of human-readable errors; empty when the order is valid."""
    errors = []

    sku = _field(order, "sku")
    if sku is _MISSING or sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN <= len(sku) <= SKU_MAX:
        errors.append(
            f"sku must be {SKU_MIN}-{SKU_MAX} characters, got {len(sku)}"
        )

    quantity = _field(order, "quantity")
    if quantity is _MISSING or quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = _field(order, "region")
    if region is _MISSING or region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = _field(order, "priority")
    if priority is _MISSING or priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors
