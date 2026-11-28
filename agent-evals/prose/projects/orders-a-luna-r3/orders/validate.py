"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed by the warehouse schema."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an over-limit order into rows no larger than the schema limit."""
    if order.quantity <= max_quantity():
        return [order]

    result = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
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
    """Return database constraint errors for *order*, or an empty list.

    Run the candidate through SQLite using the project's actual schema. This
    preserves SQLite's type affinity and CHECK semantics, so validation cannot
    drift from what the warehouse table accepts.
    """
    if order.region not in REGIONS:
        return [f"Invalid region {order.region!r}; expected one of {', '.join(REGIONS)}"]

    with sqlite3.connect(":memory:") as connection:
        connection.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError) as exc:
            return [f"Order violates database constraints: {exc}"]
    return []
