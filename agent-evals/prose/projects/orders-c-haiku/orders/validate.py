"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one CHECK or NOT NULL constraint in db/schema.sql:

- id:       TEXT PRIMARY KEY, no CHECK. Nothing per-order to enforce; key
            uniqueness is the database's job.
- sku:      TEXT NOT NULL, length(sku) BETWEEN 6 AND 16. Checked on the value as
            given, not normalized: the database never sees normalize_sku().
- quantity: INTEGER NOT NULL, BETWEEN 1 AND 250.
- region:   TEXT NOT NULL, IN ('NA', 'EU', 'APAC', 'LATAM'). Case-sensitive,
            like SQLite.
- priority: INTEGER NOT NULL DEFAULT 0, IN (0, 1, 2). A missing attribute takes
            the schema default of 0.

Types are checked strictly. The database would coerce some values (for example
the string '5' into an INTEGER column), and this module rejects them rather than
mirror that coercion. bool is rejected for the integer fields too.

The schema changed in 2026-09 (bulk limit raised, longer SKUs, LATAM). Update
these constants and the cross-check test together whenever it changes again.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
PRIORITY_DEFAULT = 0

_MISSING = object()


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry (250).

    Mirrors the ``quantity BETWEEN 1 AND 250`` CHECK in db/schema.sql.
    """
    return QUANTITY_MAX


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable errors for ``order``; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", _MISSING)
    if sku is _MISSING or sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", _MISSING)
    if quantity is _MISSING or quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", _MISSING)
    if region is _MISSING or region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {region!r}"
        )

    priority = getattr(order, "priority", _MISSING)
    if priority is _MISSING:
        priority = PRIORITY_DEFAULT
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors


def split_bulk(order: Order) -> list:
    """Split ``order`` into rows that each fit the per-row quantity limit.

    An order whose integer quantity is at most ``max_quantity()`` comes back
    unchanged as ``[order]``. A larger one becomes consecutive chunks of
    ``max_quantity()`` units, with the remainder last, and ids suffixed
    ``-1``, ``-2``, ... The chunks sum to the original quantity. Other fields
    are copied unchanged. A quantity that is not a plain integer, or is below
    1, is also returned as ``[order]`` so that ``validate_order`` reports it.
    """
    quantity = order.quantity
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    rows = []
    remaining = quantity
    part = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        rows.append(
            Order(f"{order.id}-{part}", order.sku, chunk, order.region, order.priority)
        )
        remaining -= chunk
        part += 1
    return rows
