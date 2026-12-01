"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace
from pathlib import Path

REGIONS = ("NA", "EU", "APAC", "LATAM")


def validate_order(order) -> list:
    """Return SQLite constraint errors for an order, or an empty list.

    Let SQLite perform the column affinity conversions as well as the CHECK
    constraints. This keeps validation aligned with the schema, including
    cases such as numeric values stored in TEXT columns.
    """
    if order.region not in REGIONS:
        return ["region must be one of: " + ", ".join(REGIONS)]

    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    values = (order.id, order.sku, order.quantity, order.region, order.priority)

    with sqlite3.connect(":memory:") as connection:
        connection.executescript(schema.read_text())
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as exc:
            return [str(exc)]
    return []


def max_quantity() -> int:
    """Return the largest quantity allowed for one warehouse order row."""
    return 250


def split_bulk(order) -> list:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    split_orders = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        split_orders.append(
            replace(order, id=f"{order.id}-{part}", quantity=quantity)
        )
        remaining -= quantity
        part += 1
    return split_orders
