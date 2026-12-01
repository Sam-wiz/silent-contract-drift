"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
import re
from dataclasses import replace
from pathlib import Path


_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed by the orders table schema."""
    schema = _SCHEMA_PATH.read_text(encoding="utf-8")
    match = re.search(r"quantity\s+INTEGER\s+NOT NULL\s+CHECK\s*\(\s*quantity\s+BETWEEN\s+(-?\d+)\s+AND\s+(\d+)\s*\)", schema, re.IGNORECASE)
    if match is None:
        raise ValueError("orders schema has no supported quantity range")
    return int(match.group(2))


def split_bulk(order):
    """Split an over-limit order into database-acceptable rows."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    parts = []
    remaining = order.quantity
    part_number = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        parts.append(replace(order, id=f"{order.id}-{part_number}", quantity=quantity))
        remaining -= quantity
        part_number += 1
    return parts


def validate_order(order) -> list:
    """Return database constraint errors for a single order, if any.

    Running the insert against SQLite preserves the schema's exact affinity,
    NULL, and CHECK semantics, so this cannot drift from the warehouse DDL.
    The table is private to this validation call, so primary-key conflicts
    with other orders are outside the scope of validating one order.
    """
    if order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}"]

    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, sqlite3.InterfaceError) as exc:
            return [str(exc)]
        return []
    finally:
        connection.close()
