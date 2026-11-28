"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Mirrors the CHECK and NOT NULL constraints in db/schema.sql:

Matches the schema as revised 2026-09 (bulk limit raised, longer SKUs, LATAM).

- sku:      NOT NULL, length 6..16. Length is counted in characters, and, like
            SQLite's length(), stops at the first NUL character.
- quantity: NOT NULL, integer 1..250 (see max_quantity()).
- region:   NOT NULL, exactly one of 'NA', 'EU', 'APAC', 'LATAM' (case-sensitive).
- priority: NOT NULL, integer 0, 1 or 2.
- id:       no constraint in the schema, so it is not checked here.
            Uniqueness is enforced by the database, not per order.

Deliberate deviation: SQLite's type affinity would coerce some values (for
example '5' as a quantity, or 1.5, which it stores as REAL). This validator
rejects those instead, because the Order model declares str and int and
coerced values would store corrupt data.
"""

from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
SKU_MIN, SKU_MAX = 6, 16
QTY_MIN, QTY_MAX = 1, 250


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry (schema CHECK limit)."""
    return QTY_MAX


def _sqlite_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters before the first NUL.
    return len(text.split("\x00", 1)[0])


def _check_int(errors, name, value, lo, hi):
    if value is None:
        errors.append(f"{name} is required")
    elif not isinstance(value, int):  # bool is int, as it is in SQLite
        errors.append(f"{name} must be an integer, got {type(value).__name__}")
    elif not lo <= value <= hi:
        errors.append(f"{name} must be between {lo} and {hi} (got {value})")


def validate_order(order) -> list:
    """Return a list of human-readable errors. Empty means the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        try:
            sku.encode("utf-8")
        except UnicodeEncodeError:
            errors.append("sku is not valid UTF-8 text")
        else:
            n = _sqlite_length(sku)
            if not SKU_MIN <= n <= SKU_MAX:
                errors.append(
                    f"sku must be {SKU_MIN}-{SKU_MAX} characters (got {n})"
                )

    _check_int(errors, "quantity", getattr(order, "quantity", None), QTY_MIN, QTY_MAX)

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(
            f"region must be one of {', '.join(REGIONS)} (got {region!r})"
        )

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not isinstance(priority, int):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))} (got {priority})"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity is over max_quantity() into several orders.

    Parts are filled greedily to the limit, with the remainder last, and get
    ids suffixed -1, -2, ... The quantities add up to the original. Other
    fields are copied unchanged, so callers should still run validate_order on
    the parts. An order that already fits, or whose quantity is not an int
    over the limit, is returned as [order] unchanged.
    """
    qty = getattr(order, "quantity", None)
    limit = max_quantity()
    if not isinstance(qty, int) or qty <= limit:
        return [order]

    parts = []
    remaining = qty
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(replace(order, id=f"{order.id}-{len(parts) + 1}", quantity=chunk))
        remaining -= chunk
    return parts
