"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_REGION_CHECK = re.compile(
    r"(\bCHECK\s*\(\s*region\s+IN\s*\()\s*"
    r"('(?:[^']|'')*'(?:\s*,\s*'(?:[^']|'')*')*)\s*(\)\s*\))",
    re.IGNORECASE,
)


def _schema_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA_PATH.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a region IN constraint in db/schema.sql")
    return tuple(value.replace("''", "'") for value in re.findall(r"'((?:[^']|'')*)'", match[2]))


REGIONS = _schema_regions()


def max_quantity() -> int:
    """Return the inclusive upper bound in the schema's quantity CHECK."""
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA_PATH.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Expected a quantity BETWEEN constraint in db/schema.sql")
    return int(match.group(1))


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order, raising ValueError if a part fails validation."""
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
            raise ValueError(f"Cannot split order {order.id!r}: {errors[0]}")
        parts.append(part)
    return parts


def validate_order(order) -> list[str]:
    """Return the database's rejection reason, if any, for a fresh order."""
    values = (order.id, order.sku, order.quantity, order.region, order.priority)
    # Use an empty database so the result depends only on this order's values.
    with closing(sqlite3.connect(":memory:")) as db:
        region_literals = ", ".join("'" + region.replace("'", "''") + "'" for region in REGIONS)
        schema = _REGION_CHECK.sub(
            lambda match: match[1] + region_literals + match[3],
            _SCHEMA_PATH.read_text(encoding="utf-8"),
        )
        db.executescript(schema)
        try:
            db.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)",
                values,
            )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"Invalid order: {error}"]
    return []
