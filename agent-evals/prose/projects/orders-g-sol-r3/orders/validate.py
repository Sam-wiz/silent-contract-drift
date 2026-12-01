"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_QUANTITY_CHECK = re.compile(
    r"^\s*quantity\s+INTEGER\s+NOT\s+NULL\s+CHECK\s*"
    r"\(\s*quantity\s+BETWEEN\s+-?\d+\s+AND\s+(-?\d+)\s*\)",
    re.IGNORECASE | re.MULTILINE,
)
_REGION_CHECK = re.compile(
    r"^\s*region\s+TEXT\s+NOT\s+NULL\s+CHECK\s*\(\s*region\s+IN\s*"
    r"\(\s*('(?:[^']|'')*'(?:\s*,\s*'(?:[^']|'')*')*)\s*\)\s*\)",
    re.IGNORECASE | re.MULTILINE,
)


def _read_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA_PATH.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a region IN check in the warehouse schema")
    return tuple(
        value.replace("''", "'")
        for value in re.findall(r"'((?:[^']|'')*)'", match.group(1))
    )


REGIONS = _read_regions()


def max_quantity() -> int:
    """Return the upper bound of the quantity check in the warehouse schema."""
    match = _QUANTITY_CHECK.search(_SCHEMA_PATH.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a quantity BETWEEN check in the warehouse schema")
    return int(match.group(1))


def split_bulk(order: Order) -> list[Order]:
    """Split an otherwise valid order into rows within the quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, remaining))
        for index, remaining in enumerate(range(order.quantity, 0, -limit), start=1)
    ]


def validate_order(order) -> list[str]:
    """Validate a single order against the warehouse table definition."""
    if order.region not in REGIONS:
        return [f"Invalid order (region must be one of {', '.join(REGIONS)})"]

    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"Invalid order ({error})"]
    return []
