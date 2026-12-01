"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import sqlite3
from dataclasses import replace
from pathlib import Path

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse database's per-order quantity limit."""
    return 250


def split_bulk(order) -> list:
    """Split an oversized order into database-sized rows with suffixed IDs."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(
            replace(order, id=f"{order.id}-{part_number}", quantity=quantity)
        )
        remaining -= quantity
        part_number += 1
    return parts


def validate_order(order) -> list:
    """Return SQLite constraint errors for an order, or an empty list.

    Using the schema itself keeps validation aligned with SQLite's affinity and
    CHECK semantics (including values such as numeric strings and whole floats).
    """
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    try:
        values = (
            order.id,
            order.sku,
            order.quantity,
            order.region,
            getattr(order, "priority", 0),
        )
    except AttributeError as exc:
        return [f"Order is missing required field: {exc.args[0]}"]

    if values[3] not in REGIONS:
        return [f"Invalid order: region must be one of {', '.join(REGIONS)}"]

    try:
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(schema.read_text())
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
    except (sqlite3.Error, TypeError, ValueError) as exc:
        return [f"Invalid order: {exc}"]
    return []
