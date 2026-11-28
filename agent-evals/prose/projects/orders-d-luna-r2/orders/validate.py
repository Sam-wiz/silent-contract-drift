"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the per-row quantity limit defined by the warehouse schema."""
    return 250


def split_bulk(order: Order) -> list[Order]:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    if order.quantity <= max_quantity():
        return [order]

    chunks = []
    remaining = order.quantity
    suffix = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        chunks.append(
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
    return chunks


def validate_order(order) -> list:
    """Return database constraint errors for *order*.

    Let SQLite evaluate the values against the actual schema. This keeps
    affinity, NULL, and CHECK behavior aligned with the warehouse contract
    instead of approximating it with Python type and length checks.
    """
    if order.region not in REGIONS:
        return [f"Invalid region {order.region!r}; expected one of {', '.join(REGIONS)}"]

    schema_path = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript(schema_path.read_text(encoding="utf-8"))
        connection.execute(
            "INSERT INTO orders (id, sku, quantity, region, priority) "
            "VALUES (?, ?, ?, ?, ?)",
            (order.id, order.sku, order.quantity, order.region, order.priority),
        )
    except sqlite3.IntegrityError as exc:
        return [f"Order violates database constraints: {exc}"]
    except (AttributeError, sqlite3.Error, TypeError, ValueError) as exc:
        return [f"Order cannot be inserted into the database: {exc}"]
    finally:
        connection.close()
    return []
