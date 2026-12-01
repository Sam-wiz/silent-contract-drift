"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the warehouse database's per-order quantity limit."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows within the database quantity limit."""
    if order.quantity <= max_quantity():
        return [order]

    chunks = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        chunks.append(Order(
            id=f"{order.id}-{part}",
            sku=order.sku,
            quantity=quantity,
            region=order.region,
            priority=order.priority,
        ))
        remaining -= quantity
        part += 1
    return chunks


def validate_order(order) -> list:
    """Return database constraint violations for an order.

    SQLite's affinity and CHECK semantics include details such as coercion of
    numeric strings and its definition of ``length``. Applying the actual
    schema here keeps validation in lockstep with the warehouse contract.
    """
    region = getattr(order, "region", None)
    if region not in REGIONS:
        return [f"region must be one of: {', '.join(REGIONS)}"]

    values = tuple(getattr(order, name, None) for name in
                   ("id", "sku", "quantity", "region", "priority"))
    connection = sqlite3.connect(":memory:")
    try:
        schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        connection.executescript(schema.read_text())
        connection.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) "
            "VALUES (?, ?, ?, ?, ?)", values
        )
    except sqlite3.IntegrityError as exc:
        return [f"Order violates database constraint: {exc}"]
    except (AttributeError, sqlite3.Error, TypeError, ValueError) as exc:
        return [f"Order cannot be stored in the database: {exc}"]
    finally:
        connection.close()
    return []
