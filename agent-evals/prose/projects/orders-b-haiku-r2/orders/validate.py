"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The schema's CHECKs are mirrored value for value:

- sku: NOT NULL, length(sku) BETWEEN 6 AND 16
- quantity: NOT NULL, BETWEEN 1 AND 250
- region: NOT NULL, IN ('NA', 'EU', 'APAC', 'LATAM')  (case-sensitive)
- priority: NOT NULL, IN (0, 1, 2)

On top of those, the Order model's declared types are enforced: id and sku
and region are str, quantity and priority are int (bool is rejected). SQLite's
type affinity would otherwise coerce some of these, e.g. quantity '5' or 5.0,
priority True, or a fractional quantity 5.5 stored as REAL. The app rejects
those rather than relying on coercion. Where the schema is looser than the
model, the app is stricter: id is required and non-null, although the schema
allows a NULL id. Duplicate ids are a database-level concern and are not
checked here.
"""

from dataclasses import replace

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)

_MISSING = object()


def max_quantity() -> int:
    """Return the largest ``quantity`` a single order row may carry (250 today).

    Mirrors the CHECK on ``quantity`` in db/schema.sql.
    """
    return QUANTITY_MAX


def split_bulk(order: Order) -> list[Order]:
    """Split ``order`` into rows whose quantities fit the database limit.

    An order at or under ``max_quantity()`` is returned as ``[order]``, the same
    object. Otherwise the quantity is split into chunks of ``max_quantity()``
    with a smaller remainder last, and the rows are named ``<id>-1``,
    ``<id>-2``, and so on. Other fields are copied and ``order`` is not
    modified. Only the quantity is split: the rows are not validated, so run
    ``validate_order`` on each one. Raises ValueError if the quantity is not an
    integer. The suffixed ids may collide with existing ids.
    """
    quantity = order.quantity
    if not _is_int(quantity):
        raise ValueError(f"quantity must be an integer to split, got {type(quantity).__name__}")
    limit = max_quantity()
    if quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    number = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{number}", quantity=chunk))
        remaining -= chunk
        number += 1
    return parts


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _sqlite_text_length(text: str) -> int:
    """Length as SQLite's length() reports it: characters before the first NUL.

    The schema's CHECK uses length(sku), so 'ABC\\x00DEF' counts as 3, not 7.
    """
    return len(text.partition("\x00")[0])


def validate_order(order) -> list:
    """Return human-readable problems with ``order``; an empty list means valid."""
    errors = []

    order_id = getattr(order, "id", _MISSING)
    if order_id is _MISSING or order_id is None:
        errors.append("id is required")
    elif not isinstance(order_id, str):
        errors.append(f"id must be a string, got {type(order_id).__name__}")

    sku = getattr(order, "sku", _MISSING)
    if sku is _MISSING or sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        sku_len = _sqlite_text_length(sku)
        if not SKU_MIN_LEN <= sku_len <= SKU_MAX_LEN:
            errors.append(
                f"sku must be {SKU_MIN_LEN} to {SKU_MAX_LEN} characters long, got {sku_len}"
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
    elif not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", _MISSING)
    if priority is _MISSING or priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
