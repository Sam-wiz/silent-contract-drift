"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path
import re

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_COLUMNS = ("sku", "quantity", "region", "priority")
REGIONS = ("NA", "EU", "APAC", "LATAM")
_BASE = {"sku": "ABC123", "quantity": 1, "region": "NA", "priority": 0}


def max_quantity() -> int:
    """Return the upper bound on quantity in the warehouse schema."""
    schema = _SCHEMA.read_text()
    match = re.search(r"\bquantity\s+INTEGER\s+NOT NULL\s+CHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)", schema, re.IGNORECASE)
    if match is None:
        raise ValueError("Could not find a BETWEEN upper bound for quantity in db/schema.sql")
    return int(match.group(1))


def split_bulk(order: Order) -> list[Order]:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    chunks = []
    remaining = order.quantity
    part = 1
    while remaining > 0:
        quantity = min(limit, remaining)
        chunks.append(Order(
            id=f"{order.id}-{part}",
            sku=order.sku,
            quantity=quantity,
            region=order.region,
            priority=order.priority,
        ))
        remaining -= quantity
        part += 1
    return chunks


def validate_order(order) -> list:
    """Return database constraint errors for an order.

    SQLite's column affinity is part of the contract too (for example, a
    numeric string may be stored as an integer). Probe each constrained value
    against the actual schema so this validator stays aligned with it.
    """
    errors = []
    try:
        values = {name: getattr(order, name) for name in _BASE}
    except (AttributeError, TypeError) as exc:
        return [f"order is missing a required field: {exc}"]

    for column in _COLUMNS:
        if column == "region" and values[column] not in REGIONS:
            errors.append(f"region: must be one of {', '.join(REGIONS)}")
            continue
        candidate = {"id": "validation-probe", **_BASE}
        candidate[column] = values[column]
        try:
            with sqlite3.connect(":memory:") as conn:
                conn.executescript(_SCHEMA.read_text())
                conn.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (?, ?, ?, ?, ?)",
                    tuple(candidate[name] for name in ("id", *_BASE)),
                )
        except sqlite3.IntegrityError as exc:
            errors.append(f"{column}: {exc}")
        except (sqlite3.Error, TypeError, ValueError, OverflowError) as exc:
            errors.append(f"{column}: value cannot be stored by the database ({exc})")
    return errors
