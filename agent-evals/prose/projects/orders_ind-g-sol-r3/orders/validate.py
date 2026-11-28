"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def _schema_regions() -> tuple[str, ...]:
    match = re.search(
        r"\bCHECK\s*\(\s*region\s+IN\s*\(([^)]*)\)\s*\)",
        _SCHEMA_PATH.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find the region IN check in db/schema.sql")
    return tuple(re.findall(r"'([^']*)'", match.group(1)))


REGIONS = _schema_regions()


def max_quantity() -> int:
    """Return the inclusive upper bound of the schema's quantity check."""
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA_PATH.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find the quantity BETWEEN check in db/schema.sql")
    return int(match.group(1))


def validate_order(order) -> list[str]:
    """Return the first row-level validation error, if any."""
    if order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}"]

    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError) as error:
            return [str(error)]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order or raise ValueError if a chunk is invalid."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    chunks = []
    for index, start in enumerate(range(0, order.quantity, limit), start=1):
        chunk = replace(
            order,
            id=f"{order.id}-{index}",
            quantity=min(limit, order.quantity - start),
        )
        errors = validate_order(chunk)
        if errors:
            raise ValueError(errors[0])
        chunks.append(chunk)
    return chunks
