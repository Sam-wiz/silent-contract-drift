"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import sqlite3
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row."""
    connection = sqlite3.connect(":memory:")
    try:
        schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        connection.executescript(schema.read_text(encoding="utf-8"))
        sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'orders'"
        ).fetchone()[0]
        import re

        match = re.search(r"quantity\s+BETWEEN\s+(-?\d+)\s+AND\s+(\d+)", sql, re.IGNORECASE)
        if match is None:
            raise ValueError("orders.quantity must have a BETWEEN constraint")
        return int(match.group(2))
    finally:
        connection.close()


def split_bulk(order: Order) -> list[Order]:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    chunks = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        chunks.append(Order(
            f"{order.id}-{part}", order.sku, quantity, order.region, order.priority
        ))
        remaining -= quantity
        part += 1
    return chunks


def validate_order(order) -> list:
    """Return database constraint errors for an order without persisting it.

    Using SQLite itself preserves its affinity and CHECK semantics, including
    cases such as values that SQLite can coerce to the declared column type.
    """
    if order.region not in REGIONS:
        return [f"region must be one of: {', '.join(REGIONS)}"]

    connection = sqlite3.connect(":memory:")
    try:
        schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
        connection.executescript(schema.read_text(encoding="utf-8"))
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
