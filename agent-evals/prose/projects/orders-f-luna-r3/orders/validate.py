"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one order row."""
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    text = schema.read_text()
    with sqlite3.connect(":memory:") as db:
        db.executescript(text)
        row = db.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'orders'"
        ).fetchone()
    if row is None:
        raise ValueError("db/schema.sql does not define the orders table")

    # Find the upper bound of the quantity CHECK constraint in the actual
    # schema definition rather than duplicating the current value here.
    import re

    match = re.search(r"quantity\s+BETWEEN\s+(-?\d+)\s+AND\s+(\d+)", row[0], re.IGNORECASE)
    if match is None:
        raise ValueError("orders.quantity has no supported BETWEEN constraint")
    return int(match.group(2))


def split_bulk(order) -> list:
    """Split quantities above the per-row limit into database-sized orders."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    result = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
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
    """Return the database constraint errors for an order.

    SQLite's affinity rules are part of the contract too (for example, an
    integer-like string can satisfy an INTEGER column's CHECK). Ask SQLite
    to evaluate each column using the real schema instead of approximating
    those rules in Python.
    """
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    values = {
        "id": getattr(order, "id", None),
        "sku": getattr(order, "sku", None),
        "quantity": getattr(order, "quantity", None),
        "region": getattr(order, "region", None),
        "priority": getattr(order, "priority", 0),
    }
    defaults = {"id": "validation", "sku": "ABC123", "quantity": 1,
                "region": REGIONS[0], "priority": 0}
    errors = []
    with sqlite3.connect(":memory:") as db:
        db.executescript(schema.read_text())
        for column in ("id", "sku", "quantity", "region", "priority"):
            row = defaults | {"id": f"validation-{column}", column: values[column]}
            try:
                db.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (?, ?, ?, ?, ?)",
                    tuple(row[name] for name in ("id", "sku", "quantity", "region", "priority")),
                )
            except sqlite3.IntegrityError as exc:
                errors.append(f"{column}: {exc}")
    return errors
