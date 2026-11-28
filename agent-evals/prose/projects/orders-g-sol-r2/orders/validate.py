"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

from dataclasses import replace

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse quantity limit for a single order row."""
    return 250


def validate_order(order) -> list[str]:
    errors = []
    quantity_limit = max_quantity()

    if not isinstance(order.sku, str) or not 6 <= len(order.sku) <= 16:
        errors.append("SKU must be between 6 and 16 characters long.")
    if not isinstance(order.quantity, int) or not 1 <= order.quantity <= quantity_limit:
        errors.append(f"Quantity must be an integer between 1 and {quantity_limit}.")
    if order.region not in REGIONS:
        allowed_regions = ", ".join(REGIONS[:-1])
        errors.append(f"Region must be {allowed_regions}, or {REGIONS[-1]}.")
    if not isinstance(order.priority, int) or order.priority not in (0, 1, 2):
        errors.append("Priority must be 0, 1, or 2.")

    return errors


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows that meet the warehouse limit."""
    quantity_limit = max_quantity()
    if order.quantity <= quantity_limit:
        return [order]

    first_row = replace(order, id=f"{order.id}-1", quantity=quantity_limit)
    errors = validate_order(first_row)
    if errors:
        raise ValueError(" ".join(errors))

    rows = [first_row]
    for index, offset in enumerate(
        range(quantity_limit, order.quantity, quantity_limit), start=2
    ):
        rows.append(
            replace(
                order,
                id=f"{order.id}-{index}",
                quantity=min(quantity_limit, order.quantity - offset),
            )
        )
    return rows
