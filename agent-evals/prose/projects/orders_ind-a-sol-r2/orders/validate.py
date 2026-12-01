"""App-side order validation using the warehouse SQL constraints."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_VALID_ORDER = ("validation", "ABC123", 1, "NA", 0)
_FIELD_ERRORS = (
    "Order ID could not be stored.",
    "SKU must have between 6 and 16 characters.",
    "Quantity must satisfy the warehouse quantity constraint.",
    f"Region must be one of {', '.join(REGIONS)}.",
    "Priority must be 0, 1, or 2.",
)


def max_quantity() -> int:
    """Return the inclusive upper bound of the schema's quantity check."""
    schema = _SCHEMA.read_text(encoding="utf-8")
    check = re.search(
        r"CHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        schema,
        re.IGNORECASE,
    )
    if check is None:
        raise ValueError("Could not find the quantity range in the warehouse schema")
    return int(check[1])


def _accepts(connection, values):
    region = values[3]
    if type(region) is str and region not in REGIONS:
        return False
    try:
        connection.execute(_INSERT, values)
    except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError):
        return False
    finally:
        connection.rollback()
    return True


def validate_order(order) -> list:
    """Return errors for values the schema rejects on an empty orders table."""
    values = (order.id, order.sku, order.quantity, order.region, order.priority)
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.executescript(_SCHEMA.read_text(encoding="utf-8"))
        if _accepts(connection, values):
            return []

        errors = []
        for index, message in enumerate(_FIELD_ERRORS):
            candidate = _VALID_ORDER[:index] + (values[index],) + _VALID_ORDER[index + 1:]
            if not _accepts(connection, candidate):
                errors.append(message)
        return errors or ["The order violates the warehouse schema."]


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order, raising ValueError if a split row is invalid."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    remaining = order.quantity
    while remaining > 0:
        quantity = min(remaining, limit)
        row = replace(order, id=f"{order.id}-{len(rows) + 1}", quantity=quantity)
        errors = validate_order(row)
        if errors:
            raise ValueError(" ".join(errors))
        rows.append(row)
        remaining -= quantity
    return rows
