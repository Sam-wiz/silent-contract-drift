"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the upper bound in the warehouse quantity CHECK."""
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        flags=re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Warehouse schema is missing the quantity BETWEEN check")
    return int(match.group(1))


def validate_order(order) -> list[str]:
    """Check whether a single order can be inserted into an empty warehouse table."""
    if order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}"]

    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [str(error)]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid rows, or raise ValueError if a row fails validation."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    for index, offset in enumerate(range(0, order.quantity, limit), start=1):
        row = replace(
            order,
            id=f"{order.id}-{index}",
            quantity=min(limit, order.quantity - offset),
        )
        errors = validate_order(row)
        if errors:
            raise ValueError(f"Invalid split order {row.id!r}: {errors[0]}")
        rows.append(row)
    return rows
