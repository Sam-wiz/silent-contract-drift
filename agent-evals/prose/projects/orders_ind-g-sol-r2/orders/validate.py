"""Validate a single order against the warehouse schema."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import re
import sqlite3

from .models import Order


REGIONS: tuple[str, ...] = ("NA", "EU", "APAC", "LATAM")

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_VALID_ORDER = ("validation", "ABC123", 1, REGIONS[0], 0)
_FIELD_ERRORS = (
    ("id", "ID cannot be stored by the database."),
    ("sku", "SKU must be between 6 and 16 characters long."),
    ("quantity", "Quantity must be between 1 and {maximum}."),
    ("region", f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}."),
    ("priority", "Priority must be 0, 1, or 2."),
)


def _quantity_limit(schema: str) -> int:
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+1\s+AND\s+(\d+)\s*\)",
        schema,
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Could not find the per-row quantity limit in the warehouse schema.")
    return int(match.group(1))


def max_quantity() -> int:
    """Return the maximum quantity per order row in the warehouse schema."""
    return _quantity_limit(_SCHEMA_PATH.read_text(encoding="utf-8"))


def split_bulk(order: Order) -> list[Order]:
    """Split oversized orders into valid rows, or raise ValueError if a row fails validation."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    parts = []
    for number, offset in enumerate(range(0, order.quantity, limit), start=1):
        quantity = min(order.quantity - offset, limit)
        part = replace(order, id=f"{order.id}-{number}", quantity=quantity)
        errors = validate_order(part)
        if errors:
            raise ValueError(" ".join(errors))
        parts.append(part)
    return parts


def validate_order(order) -> list[str]:
    errors = []
    schema = _SCHEMA_PATH.read_text(encoding="utf-8")
    # Each constraint in the schema applies to one field. Probe each field
    # with valid values for the others so we can report every failing field.
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(schema)
        for index, (field, message) in enumerate(_FIELD_ERRORS):
            values = list(_VALID_ORDER)
            values[index] = getattr(order, field)
            try:
                database.execute(_INSERT, values)
            except sqlite3.IntegrityError:
                if field == "quantity":
                    message = message.format(maximum=_quantity_limit(schema))
                errors.append(message)
            except (sqlite3.InterfaceError, sqlite3.ProgrammingError, OverflowError, UnicodeError):
                errors.append(f"Database cannot store the supplied {field} value.")
            finally:
                database.rollback()
    return errors
