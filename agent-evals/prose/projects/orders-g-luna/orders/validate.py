"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


# Keep the constraints here aligned with db/schema.sql. Using SQLite's own
# affinity and CHECK handling also preserves edge cases such as numeric text
# being accepted for INTEGER columns and converted by SQLite.
_SCHEMA = """
CREATE TABLE orders (
  id TEXT PRIMARY KEY,
  sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16),
  quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250),
  region TEXT NOT NULL CHECK (region IN ({region_values})),
  priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
)
""".format(region_values=", ".join(repr(region) for region in REGIONS))


_ERRORS = {
    "length(sku)": "sku must be 6 to 16 characters",
    "quantity BETWEEN 1 AND 250": "quantity must be between 1 and 250",
    "priority IN (0, 1, 2)": "priority must be 0, 1, or 2",
}

_ERRORS[
    "region IN (" + ", ".join(repr(region) for region in REGIONS) + ")"
] = "region must be " + ", ".join(REGIONS[:-1]) + f", or {REGIONS[-1]}"


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row."""
    return 250


def split_bulk(order) -> list[Order]:
    """Split an oversized order into rows no larger than the database limit."""
    if order.quantity <= max_quantity():
        return [order]

    result = []
    remaining = order.quantity
    part = 1
    while remaining:
        quantity = min(remaining, max_quantity())
        result.append(
            Order(
                id=f"{order.id}-{part}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        part += 1
    return result


def validate_order(order) -> list:
    """Return one readable error for each database constraint violation."""
    values = (
        order.id,
        order.sku,
        order.quantity,
        order.region,
        order.priority,
    )
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(_SCHEMA)
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as exc:
            message = str(exc)
            for column, error in _ERRORS.items():
                if column in message:
                    return [error]
            return [message]
        except sqlite3.Error as exc:
            return [f"order values are not accepted by the database: {exc}"]
        return []
    finally:
        connection.close()
