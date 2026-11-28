"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one constraint in db/schema.sql:

- sku:      NOT NULL, length(sku) BETWEEN 6 AND 16
- quantity: NOT NULL, quantity BETWEEN 1 AND 250
- region:   NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')   (case-sensitive, exact)
- priority: NOT NULL, priority IN (0, 1, 2)

These constants were updated to the 2026-09 schema. If db/schema.sql changes
again, update them here; the differential test in tests/test_smoke.py will
fail if they drift.

`id` has no CHECK in the schema, so it is not validated here. The schema
also does not normalize values, so the rules apply to the raw values the
order carries; `normalize_sku` is not applied first.

Known deliberate differences from raw SQLite behavior: SQLite's type affinity
silently converts some values before the CHECKs run (for example the text
'5' or the float 2.0 into an INTEGER column, or a non-integer float such as
2.5, which then passes BETWEEN). This validator rejects all of those, since
the app's Order fields are typed and such values indicate a bug upstream.
Booleans are rejected as quantity and priority values as well.
"""
from __future__ import annotations

from dataclasses import replace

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


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds `max_quantity()` into database-sized rows.

    Each piece carries at most `max_quantity()` units, the pieces sum to the
    original quantity, and they are numbered `<id>-1`, `<id>-2`, ... with the
    other fields copied unchanged. An order that already fits (including one
    with a quantity this function does not split, such as a non-integer) is
    returned as `[order]`, the same object, untouched.
    """
    quantity = order.quantity
    if not _is_int(quantity) or quantity <= max_quantity():
        return [order]

    limit = max_quantity()
    pieces = []
    remaining = quantity
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(replace(order, id=f"{order.id}-{len(pieces) + 1}", quantity=chunk))
        remaining -= chunk
    return pieces


def _is_int(value) -> bool:
    # bool is a subclass of int in Python, but it is not an integer column value
    # the app should send; reject it explicitly.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable error strings for `order`; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be text, got {type(sku).__name__}")
    elif not SKU_MIN_LEN <= len(sku) <= SKU_MAX_LEN:
        errors.append(
            f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority!r}"
        )

    return errors
