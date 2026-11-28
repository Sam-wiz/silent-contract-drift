"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the constraints in db/schema.sql:

- sku:      NOT NULL, length 6-16 characters
- quantity: NOT NULL, integer 1-250
- region:   NOT NULL, one of NA, EU, APAC, LATAM
- priority: NOT NULL, one of 0, 1, 2

The schema was last changed in 2026-09 (bulk limit raised, longer SKUs, LATAM
launch). Update these constants and the tests together if it changes again.

``id`` has no CHECK in the schema; its only constraint is uniqueness as the
PRIMARY KEY, which is a property of the whole table, not of one order, so it
is not checked here.

Types are enforced strictly (str for text, int but not bool for integers).
SQLite's type affinity would coerce some wrongly typed values (for example
'5' or 5.0 for quantity, or 5.5 stored as REAL) and let them pass. Those are
rejected here on purpose.
"""

from dataclasses import replace

from .models import Order

SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_integer(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry (250).

    Mirrors ``quantity BETWEEN 1 AND 250`` in db/schema.sql.
    """
    return QUANTITY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds ``max_quantity()`` into several rows.

    Pieces carry ``max_quantity()`` units each, with the remainder in the last
    piece, and their ids are suffixed ``-1``, ``-2``, and so on. The pieces
    sum to the original quantity. An order that already fits, or whose quantity
    is not an integer, is returned unchanged as ``[order]``.
    """
    quantity = getattr(order, "quantity", None)
    if not _is_integer(quantity) or quantity <= QUANTITY_MAX:
        return [order]

    pieces = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(remaining, QUANTITY_MAX)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return pieces


def validate_order(order) -> list:
    """Return human-readable errors for ``order``; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_integer(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_integer(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
