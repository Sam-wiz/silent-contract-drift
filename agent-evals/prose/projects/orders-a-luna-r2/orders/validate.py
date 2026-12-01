"""App-side order validation, using the warehouse schema as its authority."""

import sqlite3
from dataclasses import replace
from pathlib import Path


REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the maximum quantity allowed for one database order row."""
    return 250


def split_bulk(order):
    """Split quantities above the per-row limit into database-sized orders."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    split_orders = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        split_orders.append(replace(
            order,
            id=f"{order.id}-{part}",
            quantity=quantity,
        ))
        remaining -= quantity
        part += 1
    return split_orders


def validate_order(order) -> list:
    """Return database constraint errors for *order* as readable strings.

    SQLite applies type affinity before evaluating CHECK constraints (for
    example, a numeric string can be stored in an INTEGER column). Validating
    by inserting into an isolated table made from the actual schema keeps
    those details in sync with the warehouse contract.
    """
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    values = tuple(getattr(order, name, None) for name in
                   ("id", "sku", "quantity", "region", "priority"))
    try:
        with sqlite3.connect(":memory:") as connection:
            connection.executescript(schema.read_text(encoding="utf-8"))
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)", values
            )
    except sqlite3.IntegrityError as exc:
        message = str(exc)
        if "NOT NULL constraint failed" in message:
            column = message.rsplit(".", 1)[-1]
            return [f"{column} is required"]
        if "CHECK constraint failed" in message:
            column = message.rsplit(":", 1)[-1].strip()
            messages = {
                "length(sku) BETWEEN 6 AND 16": "sku must be 6 to 16 characters long",
                "quantity BETWEEN 1 AND 250": "quantity must be between 1 and 250",
                "priority IN (0, 1, 2)": "priority must be 0, 1, or 2",
            }
            if column == "region IN ('NA', 'EU', 'APAC', 'LATAM')":
                return [f"region must be one of {', '.join(REGIONS)}"]
            return [messages.get(column, f"database constraint failed: {column}")]
        return [f"database constraint failed: {message}"]
    except (AttributeError, TypeError, sqlite3.Error) as exc:
        return [f"order could not be checked: {exc}"]
    return []
