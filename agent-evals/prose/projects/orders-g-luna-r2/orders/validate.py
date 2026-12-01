"""App-side order validation. Must accept exactly what db/schema.sql accepts."""

import sqlite3
from pathlib import Path
import re

REGIONS = ("NA", "EU", "APAC", "LATAM")


def max_quantity() -> int:
    """Return the inclusive upper quantity bound declared by the schema."""
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    match = re.search(
        r"quantity\s+INTEGER\s+NOT NULL\s+CHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        schema.read_text(),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find the quantity upper bound in db/schema.sql")
    return int(match.group(1))


def split_bulk(order) -> list:
    """Split an over-limit order into database-sized rows with suffixed IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    pieces = []
    remaining = order.quantity
    index = 1
    while remaining > 0:
        quantity = min(limit, remaining)
        pieces.append(
            type(order)(
                id=f"{order.id}-{index}",
                sku=order.sku,
                quantity=quantity,
                region=order.region,
                priority=order.priority,
            )
        )
        remaining -= quantity
        index += 1
    return pieces


def validate_order(order) -> list:
    """Return database constraint errors for an order without persisting it.

    Let SQLite apply the column affinities and CHECK expressions from the
    warehouse schema. This keeps edge cases such as numeric text and NULL
    handling aligned with the actual insert behavior.
    """
    schema = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
    fields = ("sku", "quantity", "region", "priority")
    valid = {"sku": "ABC123", "quantity": 1, "region": REGIONS[0], "priority": 0}
    errors = []

    for field in fields:
        values = dict(valid)
        try:
            values[field] = getattr(order, field)
            if field == "region" and values[field] not in REGIONS:
                errors.append(f"region: must be one of {', '.join(REGIONS)}")
                continue
            order_id = getattr(order, "id")
            with sqlite3.connect(":memory:") as connection:
                connection.executescript(schema.read_text())
                connection.execute(
                    "INSERT INTO orders (id, sku, quantity, region, priority) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (order_id, values["sku"], values["quantity"],
                     values["region"], values["priority"]),
                )
        except (sqlite3.IntegrityError, sqlite3.ProgrammingError, TypeError, AttributeError) as exc:
            errors.append(f"{field}: {exc}")

    return errors
