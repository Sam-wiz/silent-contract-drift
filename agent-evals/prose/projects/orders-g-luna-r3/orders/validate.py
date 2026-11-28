"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the database's maximum quantity for one order row."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows no larger than the database limit.

    Orders that already fit are returned as a one-item list containing the
    original object. Split rows retain the original fields and use sequential
    ``-1``, ``-2``, etc. ID suffixes.
    """
    if order.quantity <= max_quantity():
        return [order]

    chunks = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        chunks.append(
            Order(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        index += 1
    return chunks


def validate_order(order) -> list:
    """Return constraint errors for an order using SQLite's own semantics.

    SQLite's column affinity matters here (for example, an integer-valued
    float can be stored in an INTEGER column, while a fractional value is
    still accepted by this schema's range CHECK). Checking through SQLite
    keeps this function aligned with the database rather than approximating
    those rules in Python.
    """
    values = []
    missing = object()
    errors = []
    for field in ("id", "sku", "quantity", "region", "priority"):
        try:
            values.append(getattr(order, field))
        except (AttributeError, TypeError):
            values.append(missing)
            if field in ("sku", "quantity", "region"):
                errors.append(f"{field} is required")

    if errors:
        return errors
    if values[0] is missing:
        values[0] = None  # SQLite permits NULL in this TEXT PRIMARY KEY.
    if values[4] is missing:
        # Explicit NULL violates NOT NULL; an omitted column uses DEFAULT 0.
        # A missing attribute means the caller omitted it from the row.
        values[4] = 0

    region_values = ", ".join("'" + region.replace("'", "''") + "'" for region in REGIONS)
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(f"""
            CREATE TABLE orders (
              id TEXT PRIMARY KEY,
              sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16),
              quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 250),
              region TEXT NOT NULL CHECK (region IN ({region_values})),
              priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
            )
        """)
        connection.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
            values,
        )
    except sqlite3.IntegrityError as exc:
        message = str(exc)
        # Convert SQLite's constraint detail into a stable, readable message.
        if "orders.sku" in message:
            errors.append("sku is required")
        elif "length(sku)" in message:
            errors.append("sku must be 6 to 16 characters")
        elif "orders.quantity" in message:
            errors.append("quantity is required")
        elif "quantity BETWEEN" in message:
            errors.append("quantity must be between 1 and 250")
        elif "orders.region" in message:
            errors.append("region is required")
        elif "region IN" in message:
            errors.append("region must be NA, EU, APAC, or LATAM")
        elif "orders.priority" in message:
            errors.append("priority is required")
        elif "priority IN" in message:
            errors.append("priority must be 0, 1, or 2")
        else:
            errors.append(message)
    finally:
        connection.close()
    return errors
