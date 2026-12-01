"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one order row."""
    return 250


def split_bulk(order):
    """Split an over-limit order into rows no larger than the row limit."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(replace(order, id=f"{order.id}-{index}", quantity=quantity))
        remaining -= quantity
        index += 1
    return parts


def validate_order(order) -> list:
    """Return database constraint errors for an order.

    SQLite's affinity and CHECK semantics include coercions (for example,
    numeric strings can satisfy INTEGER constraints), so use SQLite itself to
    evaluate each constrained value instead of approximating those rules in
    Python.
    """
    errors = []
    checks = (
        ("sku", "SKU must contain between 6 and 16 characters", "'ABC123'"),
        ("quantity", f"Quantity must be between 1 and {max_quantity()}", "1"),
        ("region", f"Region must be one of: {', '.join(REGIONS)}", "'NA'"),
        ("priority", "Priority must be 0, 1, or 2", "0"),
    )
    connection = sqlite3.connect(":memory:")
    try:
        region_values = ", ".join(f"'{region}'" for region in REGIONS)
        connection.execute(f"""CREATE TABLE orders (
            id TEXT PRIMARY KEY,
            sku TEXT NOT NULL CHECK (length(sku) BETWEEN 6 AND 16),
            quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND {max_quantity()}),
            region TEXT NOT NULL CHECK (region IN ({region_values})),
            priority INTEGER NOT NULL DEFAULT 0 CHECK (priority IN (0, 1, 2))
        )""")
        for column, message, fallback in checks:
            value = getattr(order, column, None)
            values = {name: default for name, default in (
                ("sku", "'ABC123'"), ("quantity", "1"),
                ("region", "'NA'"), ("priority", "0"),
            )}
            values[column] = "?"
            params = [value]
            # Keep the probe's other values valid while binding the candidate.
            sql = ("INSERT INTO orders (id, sku, quantity, region, priority) "
                   f"VALUES ('probe', {values['sku']}, {values['quantity']}, "
                   f"{values['region']}, {values['priority']})")
            try:
                connection.execute("DELETE FROM orders")
                connection.execute(sql, params)
            except (sqlite3.IntegrityError, sqlite3.Error, TypeError, ValueError):
                errors.append(message)
    finally:
        connection.close()
    return errors
