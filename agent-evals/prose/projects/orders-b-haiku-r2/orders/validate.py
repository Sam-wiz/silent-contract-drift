"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Each rule below mirrors one constraint in db/schema.sql:

- sku:      NOT NULL, length(sku) BETWEEN 6 AND 16
- quantity: NOT NULL, quantity BETWEEN 1 AND 250
- region:   NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')
- priority: NOT NULL, priority IN (0, 1, 2)

`id` is TEXT PRIMARY KEY with no CHECK; it cannot be validated per order
(uniqueness is enforced by the database at insert time), so it is not checked.

Deliberate narrowing: SQLite's INTEGER/TEXT affinity would silently coerce
some values the schema would store (True, 5.0, "5", 5.5). The model declares
these fields as int and str, so we reject anything that is not the declared
type rather than mirror the coercion.
"""

from dataclasses import replace

SKU_MIN, SKU_MAX = 6, 16
QUANTITY_MIN, QUANTITY_MAX = 1, 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse DB."""
    return QUANTITY_MAX


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; it is not a valid quantity/priority.
    return isinstance(value, int) and not isinstance(value, bool)


def _sqlite_text_length(text: str) -> int:
    # SQLite's length() on TEXT counts characters up to the first NUL byte.
    return len(text.partition("\x00")[0])


def validate_order(order) -> list:
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif not isinstance(sku, str):
        errors.append(f"sku must be a string, got {type(sku).__name__}")
    else:
        length = _sqlite_text_length(sku)
        if not SKU_MIN <= length <= SKU_MAX:
            errors.append(
                f"sku must be {SKU_MIN} to {SKU_MAX} characters, got {length}"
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
    elif not isinstance(region, str):
        errors.append(f"region must be a string, got {type(region).__name__}")
    elif region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority):
        errors.append(f"priority must be an integer, got {type(priority).__name__}")
    elif priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority}"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into rows the DB accepts.

    Full chunks of max_quantity() are emitted first, then the remainder (if any).
    Ids are suffixed -1, -2, ... in that order. An order that already fits is
    returned unchanged as a one-element list. Other fields are copied as-is.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    chunks = [limit] * (quantity // limit)
    if quantity % limit:
        chunks.append(quantity % limit)
    return [
        replace(order, id=f"{order.id}-{i}", quantity=chunk)
        for i, chunk in enumerate(chunks, start=1)
    ]
