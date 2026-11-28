"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the upper bound of the warehouse quantity CHECK constraint."""
    schema = _SCHEMA_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        schema,
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Expected a quantity BETWEEN constraint in the warehouse schema")
    return int(match[1])


def validate_order(order) -> list[str]:
    """Return the database's rejection reason for a single order, if any."""
    if isinstance(order.region, str) and order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}."]
    values = (order.id, order.sku, order.quantity, order.region, order.priority)
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except sqlite3.IntegrityError as error:
            message = str(error)
            if message.startswith("NOT NULL constraint failed: orders."):
                return [f"{message.rsplit('.', 1)[1]} is required."]
            if message.startswith("CHECK constraint failed: "):
                return [f"Order must satisfy {message.partition(': ')[2]}."]
            return [f"The database rejected the order ({message})."]
        except (sqlite3.InterfaceError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"The database could not store an order value ({error})."]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into rows, raising ValueError if any row is invalid."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    for index, offset in enumerate(range(0, order.quantity, limit), start=1):
        row = replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        errors = validate_order(row)
        if errors:
            raise ValueError(errors[0])
        rows.append(row)
    return rows
