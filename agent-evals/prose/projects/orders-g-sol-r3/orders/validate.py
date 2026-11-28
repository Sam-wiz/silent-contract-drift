"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_QUANTITY_CHECK = re.compile(
    r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
    re.IGNORECASE,
)
_REGION_CHECK = re.compile(
    r"\bCHECK\s*\(\s*region\s+IN\s*\(([^)]*)\)\s*\)",
    re.IGNORECASE,
)


def _read_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a region IN constraint in the warehouse schema")
    return tuple(region.replace("''", "'") for region in re.findall(r"'((?:[^']|'')*)'", match[1]))


REGIONS = _read_regions()


def max_quantity() -> int:
    """Return the inclusive upper bound from the warehouse quantity check."""
    match = _QUANTITY_CHECK.search(_SCHEMA.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a quantity BETWEEN constraint in the warehouse schema")
    return int(match.group(1))


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into warehouse-valid rows with numbered IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    parts = []
    for index, offset in enumerate(range(0, order.quantity, limit), start=1):
        part = replace(
            order,
            id=f"{order.id}-{index}",
            quantity=min(limit, order.quantity - offset),
        )
        errors = validate_order(part)
        if errors:
            raise ValueError(errors[0])
        parts.append(part)
    return parts


def validate_order(order) -> list:
    """Check whether the warehouse schema accepts this row in isolation."""
    if order.region not in REGIONS:
        return [f"Invalid order region. Expected one of {', '.join(REGIONS)}."]

    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            db.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"Invalid order: {error}"]
    return []
