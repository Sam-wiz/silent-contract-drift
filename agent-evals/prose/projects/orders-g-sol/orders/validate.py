"""App-side order validation using the warehouse schema."""

import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_QUANTITY_RANGE = re.compile(
    r"^\s*quantity\s+INTEGER\s+NOT\s+NULL\s+"
    r"CHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
    re.IGNORECASE | re.MULTILINE,
)
_REGION_CHECK = re.compile(
    r"\bregion\s+IN\s*\(\s*('(?:[^']|'')*'(?:\s*,\s*'(?:[^']|'')*')*)\s*\)",
    re.IGNORECASE,
)


def _read_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Could not find the allowed regions in the warehouse schema.")
    return tuple(
        value.replace("''", "'")
        for value in re.findall(r"'((?:[^']|'')*)'", match.group(1))
    )


REGIONS = _read_regions()


def max_quantity() -> int:
    """Return the upper bound in the warehouse schema's quantity constraint."""
    match = _QUANTITY_RANGE.search(_SCHEMA.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Could not find the quantity range in the warehouse schema.")
    return int(match.group(1))


def validate_order(order) -> list[str]:
    values = (order.id, order.sku, order.quantity, order.region, order.priority)
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            database.execute(_INSERT, values)
        except sqlite3.IntegrityError as error:
            message = str(error)
            if _REGION_CHECK.search(message):
                return [f"Region must be one of {', '.join(REGIONS)}."]
            if message.startswith("NOT NULL constraint failed: orders."):
                field = message.rsplit(".", 1)[-1]
                return [f"{field} is required."]
            return [f"Order violates a database constraint ({message})."]
        except (sqlite3.InterfaceError, sqlite3.ProgrammingError, OverflowError, UnicodeError) as error:
            return [f"Order contains a value SQLite cannot store ({error})."]
    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid rows with numbered IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    rows = []
    for number, start in enumerate(range(0, order.quantity, limit), start=1):
        row = replace(
            order,
            id=f"{order.id}-{number}",
            quantity=min(limit, order.quantity - start),
        )
        errors = validate_order(row)
        if errors:
            raise ValueError(" ".join(errors))
        rows.append(row)
    return rows
