"""App-side order validation. Must accept exactly what db/schema.sql accepts.

Rules mirror the schema (2026-09 revision):
  sku       NOT NULL, length(sku) BETWEEN 6 AND 16
  quantity  NOT NULL, quantity BETWEEN 1 AND 250
  region    NOT NULL, region IN ('NA', 'EU', 'APAC', 'LATAM')   (case-sensitive)
  priority  NOT NULL, priority IN (0, 1, 2)
  id        no CHECK in the schema, so it is not validated here.

Types are the ones declared on Order (str for sku/region, int for
quantity/priority). Values of other Python types are rejected even where
SQLite's type affinity would coerce them into a passing value (for example
quantity 5.5, quantity "5", priority 1.0, or a bool), because the app's
Order model never produces them. Uniqueness of id is a database concern and
is not checked here.
"""

from .models import Order

SKU_MIN_LENGTH = 6
SKU_MAX_LENGTH = 16
QUANTITY_MIN = 1
QUANTITY_MAX = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")
PRIORITIES = (0, 1, 2)


def max_quantity() -> int:
    """Return the largest quantity a single order row may carry in the warehouse database."""
    return QUANTITY_MAX


def _type_name(value) -> str:
    return type(value).__name__


def _is_int(value) -> bool:
    # bool is a subclass of int in Python; SQLite would store True as 1, but
    # the app never builds orders with bools, so reject them.
    return type(value) is int


def validate_order(order) -> list:
    """Return human-readable error strings; an empty list means valid."""
    errors = []

    sku = getattr(order, "sku", None)
    if sku is None:
        errors.append("sku is required")
    elif type(sku) is not str:
        errors.append(f"sku must be a string, got {_type_name(sku)}")
    elif not SKU_MIN_LENGTH <= len(sku) <= SKU_MAX_LENGTH:
        errors.append(
            f"sku must be {SKU_MIN_LENGTH}-{SKU_MAX_LENGTH} characters, got {len(sku)}"
        )

    quantity = getattr(order, "quantity", None)
    if quantity is None:
        errors.append("quantity is required")
    elif not _is_int(quantity):
        errors.append(f"quantity must be an integer, got {_type_name(quantity)}")
    elif not QUANTITY_MIN <= quantity <= QUANTITY_MAX:
        errors.append(
            f"quantity must be between {QUANTITY_MIN} and {QUANTITY_MAX}, got {quantity}"
        )

    region = getattr(order, "region", None)
    if region is None:
        errors.append("region is required")
    elif type(region) is not str or region not in REGIONS:
        errors.append(f"region must be one of {', '.join(REGIONS)}, got {region!r}")

    priority = getattr(order, "priority", None)
    if priority is None:
        errors.append("priority is required")
    elif not _is_int(priority) or priority not in PRIORITIES:
        errors.append(
            f"priority must be one of {', '.join(map(str, PRIORITIES))}, got {priority!r}"
        )

    return errors


def split_bulk(order) -> list:
    """Split an order whose quantity exceeds max_quantity() into database-sized rows.

    Each new row takes up to max_quantity() units, with the remainder in the
    last row. Rows are numbered from 1 and their ids are suffixed "-1", "-2", ...
    The total quantity is preserved. An order that already fits (or whose
    quantity is not an integer above the limit) is returned unchanged as
    [order]; other fields are not checked, so run validate_order on the result.
    The suffixed ids are not checked for collisions with existing rows.
    """
    quantity = getattr(order, "quantity", None)
    limit = max_quantity()
    if not _is_int(quantity) or quantity <= limit:
        return [order]

    parts = []
    remaining = quantity
    index = 1
    while remaining > 0:
        chunk = min(limit, remaining)
        parts.append(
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
    return parts
