"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import sqlite3
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed by the warehouse schema."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows at or below the warehouse limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    split_orders = []
    remaining = order.quantity
    suffix = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        split_orders.append(
            Order(
                id=f"{order.id}-{suffix}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        suffix += 1
    return split_orders


def validate_order(order) -> list:
    """Return database constraint errors for an order, or an empty list.

    Run the values through the same SQLite schema used by the warehouse. This
    keeps validation aligned with SQLite's type affinity and CHECK semantics,
    including edge cases that are easy to implement differently in Python.
    """
    if order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}"]

    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    values = (order.id, order.sku, order.quantity, order.region, order.priority)

    with sqlite3.connect(":memory:") as connection:
        connection.executescript(schema.read_text(encoding="utf-8"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as exc:
            return [str(exc)]
    return []
