"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_MAX_QUANTITY = 250
_CHECK_ERRORS = {
    "length(sku) BETWEEN 6 AND 16": "SKU must have a length of 6 to 16.",
    f"quantity BETWEEN 1 AND {_MAX_QUANTITY}": (
        f"Quantity must be between 1 and {_MAX_QUANTITY}."
    ),
    f"region IN {REGIONS!r}": (
        f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}."
    ),
    "priority IN (0, 1, 2)": "Priority must be 0, 1, or 2.",
}


def max_quantity() -> int:
    """Return the largest quantity allowed in a single warehouse order row."""
    return _MAX_QUANTITY


def split_bulk(order: Order) -> list[Order]:
    """Split an otherwise valid order into rows within the quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        for index, offset in enumerate(range(0, order.quantity, limit), start=1)
    ]


def validate_order(order) -> list[str]:
    """Validate a single order using SQLite's constraints and type affinity."""
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            connection.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except sqlite3.IntegrityError as error:
            kind, _, detail = str(error).partition(": ")
            if kind == "CHECK constraint failed":
                return [_CHECK_ERRORS.get(detail, str(error))]
            if kind == "NOT NULL constraint failed":
                return [f"{detail.removeprefix('orders.').capitalize()} is required."]
            return [str(error)]
        except (sqlite3.ProgrammingError, OverflowError, UnicodeEncodeError) as error:
            return [f"Order contains a value SQLite cannot store: {error}"]
    return []
