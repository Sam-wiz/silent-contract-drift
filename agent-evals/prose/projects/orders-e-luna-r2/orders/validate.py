"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace
from pathlib import Path


_SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one order row by the schema."""
    return 250


def split_bulk(order) -> list:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    result = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        result.append(replace(order, id=f"{order.id}-{part}", quantity=quantity))
        remaining -= quantity
        part += 1
    return result


def validate_order(order) -> list:
    """Return an error when the order cannot be inserted under the warehouse schema.

    SQLite applies type affinity before evaluating CHECK constraints, so using
    the schema itself keeps this validation aligned with its actual behavior.
    """
    if order.region not in REGIONS:
        return [f"Invalid region {order.region!r}; expected one of {', '.join(REGIONS)}"]

    try:
        values = (order.id, order.sku, order.quantity, order.region, order.priority)
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(_SCHEMA.read_text())
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
    except (sqlite3.IntegrityError, sqlite3.ProgrammingError, AttributeError, OSError) as exc:
        return [f"Order violates database constraints: {exc}"]
    return []
