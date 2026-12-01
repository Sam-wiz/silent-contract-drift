"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def _schema_regions() -> tuple[str, ...]:
    constraint = re.search(
        r"\bCHECK\s*\(\s*region\s+IN\s*\(([^)]+)\)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if constraint is None:
        raise ValueError("Expected a region IN constraint in db/schema.sql")
    return tuple(re.findall(r"'([^']+)'", constraint[1]))


REGIONS = _schema_regions()


def max_quantity() -> int:
    """Return the inclusive upper bound from the schema's quantity CHECK."""
    constraint = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if constraint is None:
        raise ValueError("Expected a quantity BETWEEN constraint in db/schema.sql")
    return int(constraint[1])


def validate_order(order) -> list:
    """Return the first validation error, or an empty list if the order is valid."""
    if order.region not in REGIONS:
        return [f"region must be one of {', '.join(REGIONS)}"]

    values = (order.id, order.sku, order.quantity, order.region, order.priority)
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError,
                UnicodeEncodeError) as error:
            return [str(error)]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into quantity-limited orders with numbered IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        for index, offset in enumerate(range(0, order.quantity, limit), start=1)
    ]
