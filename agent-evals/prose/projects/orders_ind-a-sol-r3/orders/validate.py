"""App-side order validation using the warehouse schema."""

import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_MAX_QUANTITY = 250  # Upper bound in the quantity CHECK in db/schema.sql.
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_FIELDS = (
    ("id", "ID", "must be a value SQLite can store"),
    ("sku", "SKU", "must be non-null and have a length of 6 to 16"),
    ("quantity", "Quantity", f"must be between 1 and {_MAX_QUANTITY}"),
    ("region", "Region", f"must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}"),
    ("priority", "Priority", "must be 0, 1, or 2"),
)
_VALID_VALUES = ("validation", "ABC123", 1, "NA", 0)
_BINDING_ERRORS = (
    sqlite3.InterfaceError,
    sqlite3.ProgrammingError,
    OverflowError,
    UnicodeEncodeError,
)


def max_quantity() -> int:
    """Return the warehouse schema's per-order quantity limit."""
    return _MAX_QUANTITY


def split_bulk(order: Order) -> list[Order]:
    """Split oversized orders into valid rows with numbered IDs.

    Raise ValueError if a split row fails validation.
    """
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    orders = []
    for index, offset in enumerate(range(0, order.quantity, limit), start=1):
        part = replace(
            order,
            id=f"{order.id}-{index}",
            quantity=min(limit, order.quantity - offset),
        )
        errors = validate_order(part)
        if errors:
            raise ValueError(" ".join(errors))
        orders.append(part)
    return orders


def validate_order(order) -> list[str]:
    values = tuple(getattr(order, field) for field, _, _ in _FIELDS)
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            db.execute(_INSERT, values)
        except (sqlite3.IntegrityError, *_BINDING_ERRORS) as error:
            errors = []
            # Isolate each field so one invalid value cannot hide another.
            for index, (_, label, requirement) in enumerate(_FIELDS):
                candidate = list(_VALID_VALUES)
                candidate[index] = values[index]
                try:
                    db.execute(_INSERT, candidate)
                except sqlite3.IntegrityError:
                    errors.append(f"{label} {requirement}.")
                except _BINDING_ERRORS:
                    errors.append(f"{label} must be a value SQLite can store.")
                finally:
                    db.rollback()
            return errors or [f"Order could not be stored: {error}"]
    return []
