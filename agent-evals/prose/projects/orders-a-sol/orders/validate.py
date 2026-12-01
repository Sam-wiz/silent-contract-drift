"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order

REGIONS = ("NA", "EU", "APAC", "LATAM")

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_FIELDS = ("id", "sku", "quantity", "region", "priority")
_VALID_VALUES = ("validation", "ABC123", 1, REGIONS[0], 0)


def max_quantity() -> int:
    """Return the upper bound of the warehouse quantity CHECK constraint."""
    constraint = re.search(
        r"^\s*quantity\s+INTEGER\s+NOT\s+NULL\s+CHECK\s*\("
        r"\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        re.IGNORECASE | re.MULTILINE,
    )
    if constraint is None:
        raise ValueError("Could not find the quantity limit in db/schema.sql")
    return int(constraint.group(1))


def split_bulk(order: Order) -> list[Order]:
    """Split an otherwise valid order into rows within the quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        for index, offset in enumerate(range(0, order.quantity, limit), start=1)
    ]


def _insert_error(connection, values):
    try:
        connection.execute(_INSERT, values)
    except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
        return str(error)
    connection.rollback()
    return None


def validate_order(order) -> list[str]:
    """Return errors for inserting one order into an empty warehouse table."""
    values = tuple(getattr(order, field) for field in _FIELDS)
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(_SCHEMA.read_text(encoding="utf-8"))
        error = _insert_error(connection, values)
        if error is None:
            return []

        # Substitute one value at a time so SQLite can report every invalid field.
        errors = []
        for index, field in enumerate(_FIELDS):
            field_values = _VALID_VALUES[:index] + (values[index],) + _VALID_VALUES[index + 1:]
            field_error = _insert_error(connection, field_values)
            if field_error is not None:
                if field == "region":
                    field_error = f"expected one of {', '.join(REGIONS)}"
                errors.append(f"Invalid {field}: {field_error}")
        return errors or [f"Invalid order: {error}"]
