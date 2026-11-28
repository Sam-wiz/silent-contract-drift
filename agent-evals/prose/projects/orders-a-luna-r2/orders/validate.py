"""App-side order validation, using the warehouse schema as its authority."""

import sqlite3
from dataclasses import replace
from pathlib import Path


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_FIELDS = ("id", "sku", "quantity", "region", "priority")
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the largest quantity allowed for one warehouse order row."""
    return 250


def split_bulk(order) -> list:
    """Split an over-limit order into rows within the warehouse quantity cap."""
    if order.quantity <= max_quantity():
        return [order]

    pieces = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(remaining, max_quantity())
        pieces.append(replace(order, id=f"{order.id}-{part}", quantity=quantity))
        remaining -= quantity
        part += 1
    return pieces


def validate_order(order) -> list:
    """Return SQLite constraint errors for an order; return [] when insertable.

    Running the actual schema here preserves SQLite's affinity and CHECK
    semantics, including values that Python-side type checks might reject.
    """
    values = tuple(getattr(order, field, None) for field in _FIELDS)
    with sqlite3.connect(":memory:") as connection:
        connection.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as exc:
            if "region IN" in str(exc):
                return [f"region must be one of: {', '.join(REGIONS)}"]
            return [f"Order violates database constraints: {exc}"]
    return []
