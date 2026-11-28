"""App-side order validation, using the warehouse schema as its authority."""

import sqlite3
from dataclasses import replace
from pathlib import Path
import re
from uuid import uuid4


_SCHEMA = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")
_FIELDS = ("sku", "quantity", "region", "priority")
_BASE = {"sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}


def max_quantity() -> int:
    """Return the upper bound in the warehouse quantity CHECK constraint."""
    ddl = _SCHEMA.read_text(encoding="utf-8")
    match = re.search(
        r"CHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        ddl,
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find quantity upper bound in warehouse schema")
    return int(match.group(1))


def split_bulk(order) -> list:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    parts = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(remaining, limit)
        parts.append(
            replace(order, id=f"{order.id}-{index}", quantity=quantity)
        )
        remaining -= quantity
        index += 1
    return parts


def validate_order(order) -> list[str]:
    """Return constraint errors for ``order`` without changing the database.

    Each constrained column is checked by inserting its value into a temporary
    table created from the actual schema. This preserves SQLite's affinity,
    NULL, and CHECK semantics instead of approximating them with Python types.
    ``id`` is intentionally not checked: the schema has no NOT NULL or CHECK
    constraint on it, and uniqueness depends on the contents of the database.
    """
    errors = []
    ddl = _SCHEMA.read_text(encoding="utf-8")
    values = {field: getattr(order, field, None) for field in _FIELDS}

    with sqlite3.connect(":memory:") as connection:
        connection.executescript(ddl)
        for field in _FIELDS:
            if field == "region" and values[field] not in REGIONS:
                errors.append(f"{field} violates the database constraint")
                continue
            candidate = dict(_BASE)
            candidate[field] = values[field]
            try:
                connection.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (f"validation-{uuid4().hex}", *(candidate[name] for name in _FIELDS)),
                )
            except sqlite3.IntegrityError:
                errors.append(f"{field} violates the database constraint")

    return errors
