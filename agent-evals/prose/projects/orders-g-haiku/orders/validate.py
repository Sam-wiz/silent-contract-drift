"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Constraints mirrored from db/schema.sql:

- sku:      NOT NULL, length(sku) BETWEEN 6 AND 16
- quantity: NOT NULL, quantity BETWEEN 1 AND 250
- region:   NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')   (case-sensitive)
- priority: NOT NULL, priority IN (0, 1, 2)

These limits track the 2026-09 revision of the schema (longer SKUs, bulk
quantity limit raised, LATAM region added). If the schema changes again, update
the constants below and the differential test in ``tests/test_smoke.py``.

Two SQLite details are mirrored deliberately:

- ``length()`` on text counts characters before the first NUL, so the SKU
  length is measured the same way.
- A SKU that cannot be encoded as UTF-8 (lone surrogates) cannot be bound by
  the database driver at all, so it is rejected.

Deliberate deviation: SQLite's type affinity would coerce values such as the
string ``"5"``, the float ``5.0`` or ``True`` into INTEGER columns. The app
rejects those. ``Order`` declares ``str``/``int`` fields, and silently
coercing them would be a bug, so only values of the declared types are
accepted.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry in the warehouse database.

    This is the upper bound of the ``quantity BETWEEN 1 AND 250`` CHECK in
    ``db/schema.sql``.
    """
    return QUANTITY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split an order whose quantity exceeds ``max_quantity()`` into database-sized rows.

    The returned rows carry the same sku, region and priority. Their quantities
    are ``max_quantity()`` each, with a final remainder row, and they sum to the
    original quantity. Ids are the original id with ``-1``, ``-2``, … appended.

    An order that already fits, or whose quantity is not an integer above the
    limit, is returned as ``[order]`` unchanged, so ``validate_order`` can still
    report any problem with it.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    rows = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        rows.append(
            Order(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=chunk,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= chunk
        index += 1
    return rows


def _sqlite_length(text: str) -> int:
    """Length as SQLite's length() computes it for TEXT: characters before the first NUL."""
    nul = text.find("\x00")
    return len(text) if nul == -1 else nul


def _is_int(value) -> bool:
    # bool is a subclass of int in Python but is not an INTEGER order field.
    return isinstance(value, int) and not isinstance(value, bool)


def validate_order(order) -> list:
    """Return human-readable error strings for ``order``; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        try:
            sku.encode("utf-8")
        except UnicodeEncodeError:
            errors.append("sku must be valid UTF-8 text")
        else:
            length = _sqlite_length(sku)
            if not SKU_MIN_LEN <= length <= SKU_MAX_LEN:
                errors.append(
                    f"sku must be {SKU_MIN_LEN}-{SKU_MAX_LEN} characters, got {length}"
                )

    quantity = getattr(order, "quantity", None)
    if not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {type(quantity).__name__}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
