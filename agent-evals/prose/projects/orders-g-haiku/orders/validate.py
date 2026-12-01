"""App-side order validation. Must accept exactly what db/schema.sql accepts.

The rules below mirror the CHECK constraints in db/schema.sql. If the schema
changes, change this file to match.

Deliberate choices where SQLite is looser than we are:
- Types are strict: sku must be a str, quantity and priority must be int
  (bool is rejected even though it is an int subclass). SQLite would coerce
  some other types (e.g. 2.0 -> 2, or store 2.5 as REAL), which we do not
  want the app to rely on.
- sku and region are not normalized or stripped. The database compares the
  exact value, so this function validates the value as given.
- id is not checked: the schema places no CHECK on it, and uniqueness is a
  property of the whole table, not of a single order.
"""

from .models import Order

SKU_MIN_LEN = 6
SKU_MAX_LEN = 16  # schema: length(sku) BETWEEN 6 AND 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250  # schema: quantity BETWEEN 1 AND 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)
PRIORITY_DEFAULT = 0  # schema: priority INTEGER NOT NULL DEFAULT 0


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into rows the database accepts.

    Pieces are filled to max_quantity() and the remainder goes last, so 600
    becomes 250, 250, 100. Ids are suffixed -1, -2, ... Returns [order] (the
    same object) when the quantity already fits, or when it is not an integer,
    which validate_order reports instead. Only quantity is split; other fields
    are copied as given and are not validated here.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    priority = getattr(order, "priority", PRIORITY_DEFAULT)
    pieces = []
    remaining = quantity
    n = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        pieces.append(
            Order(
                id=f"{order.id}-{n}",
                sku=order.sku,
                quantity=chunk,
                region=order.region,
                priority=priority,
            )
        )
        remaining -= chunk
        n += 1
    return pieces


def validate_order(order) -> list:
    """Return a list of human-readable error strings; empty if the order is valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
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
        errors.append(
            f"region must be one of {', '.join(REGIONS)}, got {region!r}"
        )

    # The column has DEFAULT 0, so an absent attribute means 0. An explicit
    # None would insert NULL, which NOT NULL rejects.
    priority = getattr(order, "priority", PRIORITY_DEFAULT)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(str(p) for p in PRIORITIES)}, got {priority}"
        )

    return errors
