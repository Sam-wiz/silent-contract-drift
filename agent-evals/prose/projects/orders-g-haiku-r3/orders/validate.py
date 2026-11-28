"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Constraints mirrored from db/schema.sql:
  sku       TEXT NOT NULL, length(sku) BETWEEN 6 AND 16
  quantity  INTEGER NOT NULL, quantity BETWEEN 1 AND 250
  region    TEXT NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')
  priority  INTEGER NOT NULL DEFAULT 0, priority IN (0, 1, 2)

The schema was revised in 2026-09 (bulk limit raised, longer SKUs, LATAM
added). If db/schema.sql changes again, update the constants below and the
differential test in tests/test_smoke.py together.

The schema places no constraint on ``id`` beyond being the primary key, so it
is not checked here. Uniqueness cannot be checked without the database.

Type rules are stricter than SQLite's type affinity: text fields must be
``str``, integer fields must be ``int`` (``bool`` and ``float`` are rejected).
SQLite would silently coerce some of those, e.g. a float 5.5 in an INTEGER
column is stored as REAL and passes the range check. Rejecting them here is a
deliberate tightening, not a mirror of the database.
"""
from dataclasses import replace
from typing import List

from .models import Order


SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry.

    This is the upper bound of the ``quantity`` CHECK in db/schema.sql
    (currently 250). Values above it fail at insert time in the database.
    """
    return QUANTITY_MAX


def split_bulk(order: Order) -> List[Order]:
    """Split an order whose quantity exceeds ``max_quantity()`` into several rows.

    Returns ``[order]`` (the same object) when the order already fits, or when
    its quantity is not an integer above the limit, so validation can report
    it. Otherwise returns orders with quantities of ``max_quantity()`` each,
    plus one smaller remainder row, and ids suffixed ``-1``, ``-2``, ... in
    order. The quantities always sum to the original quantity. Only the
    quantity and id change; other fields are copied as they are and are not
    validated here, so run ``validate_order`` on each piece.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= QUANTITY_MAX:
        return [order]

    pieces = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(QUANTITY_MAX, remaining)
        pieces.append(replace(order, id=f"{order.id}-{index}", quantity=chunk))
        remaining -= chunk
        index += 1
    return pieces


def validate_order(order) -> list:
    """Return human-readable error strings for ``order``; empty if valid.

    ``order`` is any object with ``sku``, ``quantity``, ``region`` and
    ``priority`` attributes (e.g. ``orders.models.Order``). The SKU is checked
    as given, not after ``normalize_sku``, because that is the value the
    database stores.
    """
    errors = []

    sku = order.sku
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    elif not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters, got {len(sku)}"
        )

    quantity = order.quantity
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = order.region
    if not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = order.priority
    if not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
