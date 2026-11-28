"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace
from pathlib import Path


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed by the warehouse schema."""
    return 250


def split_bulk(order) -> list:
    """Split an over-limit order into rows no larger than the schema limit."""
    if order.quantity <= max_quantity():
        return [order]

    split_orders = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        split_orders.append(replace(
            order,
            id=f"{order.id}-{part}",
            quantity=quantity,
        ))
        remaining -= quantity
        part += 1
    return split_orders


def validate_order(order) -> list:
    """Return database constraint errors for one order.

    Use SQLite itself as the contract oracle so its affinity and CHECK
    semantics (including accepted numeric strings and integral floats) stay
    aligned with the warehouse schema.
    """
    values = tuple(getattr(order, name, None) for name in
                   ("id", "sku", "quantity", "region", "priority"))
    if values[3] not in REGIONS:
        return [f"Invalid region: {values[3]!r}; expected one of {', '.join(REGIONS)}"]
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(_SCHEMA.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
    except sqlite3.IntegrityError as exc:
        return [f"Order violates database constraints: {exc}"]
    except (sqlite3.Error, TypeError, ValueError) as exc:
        return [f"Order cannot be stored by the database: {exc}"]
    return []
