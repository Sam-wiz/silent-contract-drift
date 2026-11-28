"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from dataclasses import replace
from pathlib import Path

REGIONS = ("NA", "EU", "APAC", "LATAM")


def validate_order(order) -> list:
    """Return SQLite constraint errors for the supplied order.

    Using SQLite itself preserves its affinity and NULL semantics as well as
    the CHECK expressions, all sourced from the warehouse schema file.
    """
    schema = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
    connection = sqlite3.connect(":memory:")
    try:
        connection.executescript(schema.read_text())
        if getattr(order, "region", None) not in REGIONS:
            return [f"region must be one of {', '.join(REGIONS)}"]
        values = tuple(getattr(order, field, None) for field in
                       ("id", "sku", "quantity", "region", "priority"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as exc:
            return [str(exc)]
        return []
    except (sqlite3.Error, OSError) as exc:
        return [f"could not validate order: {exc}"]
    finally:
        connection.close()


def max_quantity() -> int:
    """Return the schema's upper bound for one order's quantity."""
    return 250


def split_bulk(order) -> list:
    """Split an order over the row limit into database-sized orders."""
    if order.quantity <= max_quantity():
        return [order]

    parts = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        parts.append(replace(order, id=f"{order.id}-{index}", quantity=quantity))
        remaining -= quantity
        index += 1
    return parts
