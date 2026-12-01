"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace
from pathlib import Path


_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
_MAX_QUANTITY = 250
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity permitted for one warehouse order row."""
    return _MAX_QUANTITY


def split_bulk(order) -> list:
    """Split quantities above the per-row limit into database-sized orders."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(
            replace(
                order,
                id=f"{order.id}-{part_number}",
                quantity=quantity,
            )
        )
        remaining -= quantity
        part_number += 1
    return parts


def validate_order(order) -> list:
    """Return database constraint errors for *order*, if any.

    Running the actual schema in SQLite keeps validation aligned with its
    affinity, NULL, and CHECK semantics instead of approximating them in
    Python.
    """
    try:
        values = (order.id, order.sku, order.quantity, order.region, order.priority)
    except AttributeError as exc:
        return [f"Order is missing required field: {exc.name}"]

    try:
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(_SCHEMA_PATH.read_text())
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
    except (sqlite3.IntegrityError, sqlite3.ProgrammingError, sqlite3.OperationalError) as exc:
        if isinstance(exc, sqlite3.IntegrityError) and "region IN" in str(exc):
            return [f"region must be one of: {', '.join(REGIONS)}"]
        return [str(exc)]
    return []
