"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_REGION_CHECK = re.compile(r"\bregion\s+IN\s*\(([^)]*)\)", re.IGNORECASE)


def _schema_regions() -> tuple[str, ...]:
    constraint = _REGION_CHECK.search(_SCHEMA_PATH.read_text(encoding="utf-8"))
    if constraint is None:
        raise ValueError("The schema is missing the region check.")
    return tuple(re.findall(r"'([^']*)'", constraint.group(1)))


REGIONS = _schema_regions()

_CHECK_MESSAGES = {
    "length(sku) BETWEEN 6 AND 16": "SKU length must be between 6 and 16.",
    "quantity BETWEEN 1 AND 250": "Quantity must be between 1 and 250.",
    "priority IN (0, 1, 2)": "Priority must be 0, 1, or 2.",
}


def max_quantity() -> int:
    """Return the inclusive per-order quantity limit from the schema."""
    schema = _SCHEMA_PATH.read_text(encoding="utf-8")
    constraint = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        schema,
        re.IGNORECASE,
    )
    if constraint is None:
        raise ValueError("The schema is missing the quantity range check.")
    return int(constraint.group(1))


def validate_order(order) -> list[str]:
    """Validate an order against the schema for a single insert."""
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except sqlite3.IntegrityError as error:
            detail = str(error)
            constraint = detail.removeprefix("CHECK constraint failed: ")
            if _REGION_CHECK.fullmatch(constraint):
                allowed = ", ".join((*REGIONS[:-1], f"or {REGIONS[-1]}"))
                return [f"Region must be {allowed}."]
            return [_CHECK_MESSAGES.get(constraint, detail)]
        except (sqlite3.DataError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"Order contains a value SQLite cannot store ({error})."]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split oversized orders, raising ValueError if a part fails validation."""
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
            raise ValueError(" ".join(errors))
        parts.append(part)
    return parts
