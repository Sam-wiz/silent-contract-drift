"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import re
import sqlite3
from dataclasses import replace
from pathlib import Path


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
REGIONS = ("NA", "EU", "APAC", "LATAM")
_FIELDS = ("sku", "quantity", "region", "priority")
_BASE = {"id": "__validation_probe__", "sku": "ABC123", "quantity": 1,
         "region": REGIONS[0], "priority": 0}


def max_quantity() -> int:
    """Return the upper quantity bound declared by the warehouse schema."""
    schema = _SCHEMA.read_text(encoding="utf-8")
    match = re.search(
        r"\bquantity\s+INTEGER\s+NOT\s+NULL\s+CHECK\s*\(\s*quantity"
        r"\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        schema,
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find quantity upper bound in db/schema.sql")
    return int(match.group(1))


def split_bulk(order):
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(limit, remaining)
        rows.append(replace(order, id=f"{order.id}-{part}", quantity=quantity))
        remaining -= quantity
        part += 1
    return rows


def validate_order(order) -> list:
    """Return one readable error per field rejected by the warehouse schema.

    Let SQLite perform the checks so its column affinity and CHECK semantics
    stay identical to the database, including coercions such as ``"2"`` to an
    integer. The schema intentionally permits a NULL id (TEXT PRIMARY KEY in
    a regular SQLite rowid table), so id is not independently rejected here.
    """
    errors = []
    schema = _SCHEMA.read_text(encoding="utf-8")
    for field in _FIELDS:
        value = getattr(order, field, 0 if field == "priority" else None)
        if field == "region" and value not in REGIONS:
            accepted = ", ".join(REGIONS)
            errors.append(f"region: must be one of {accepted}")
            continue
        row = {**_BASE, field: value}
        try:
            with sqlite3.connect(":memory:") as connection:
                connection.executescript(schema)
                connection.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (?, ?, ?, ?, ?)",
                    tuple(row[name] for name in ("id", "sku", "quantity", "region", "priority")),
                )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, sqlite3.InterfaceError) as exc:
            errors.append(f"{field}: {exc}")
    return errors
