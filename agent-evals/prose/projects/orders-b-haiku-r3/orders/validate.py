"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the CHECK constraints in db/schema.sql:

- sku:      TEXT NOT NULL, length 6..16
- quantity: INTEGER NOT NULL, 1..250
- region:   TEXT NOT NULL, one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive)
- priority: INTEGER NOT NULL, one of 0, 1, 2

``id`` is TEXT PRIMARY KEY with no CHECK; uniqueness is a cross-row property
and cannot be checked for a single order, so only the type is enforced here.

Deliberate deviations from raw SQLite behaviour (documented, not accidental):

- Non-``str`` values for text columns and non-``int`` values (including
  ``bool`` and ``float``) for integer columns are rejected. SQLite would coerce
  some of these (e.g. ``1.5`` into an INTEGER-affinity column, or ``True`` as
  ``1``); the app model never produces them, so accepting them would only hide
  bugs.
- ``None`` is rejected for ``id`` even though SQLite accepts NULL in a non-integer
  PRIMARY KEY.
"""

from dataclasses import replace

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry.

    This is the upper bound of the ``quantity`` CHECK in ``db/schema.sql``
    (currently ``BETWEEN 1 AND 250``), the same value ``validate_order`` enforces.
    """
    return QUANTITY_MAX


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
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if not isinstance(region, str) or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}"
        )

    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds ``max_quantity()`` into database-sized rows.

    The quantity is cut into chunks of at most ``max_quantity()``, with any
    remainder in the last chunk. Chunks are numbered from 1 and appended to the
    id as ``-1``, ``-2``, and so on. Every other field, including priority, is
    copied unchanged.

    If the order already fits (quantity within the limit, or a value that is
    not an integer, which ``validate_order`` reports), the same ``order`` object
    is returned unchanged in a one-item list.
    """
    limit = max_quantity()
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    rows = []
    remaining = quantity
    part = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        rows.append(replace(order, id=f"{order.id}-{part}", quantity=chunk))
        remaining -= chunk
        part += 1
    return rows
