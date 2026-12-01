"""Validate a single order against the warehouse schema."""
from contextlib import closing
from dataclasses import replace
from pathlib import Path
import re
import sqlite3

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_REGION_CHECK = re.compile(r"\bCHECK\s*\(\s*region\s+IN\s*\(([^)]+)\)\s*\)", re.IGNORECASE)


def _allowed_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a region IN constraint in the warehouse schema")
    return tuple(value.replace("''", "'") for value in re.findall(r"'((?:''|[^'])*)'", match.group(1)))


REGIONS = _allowed_regions()
_INSERT = "INSERT INTO orders (id, sku, quantity, region, priority) VALUES (?, ?, ?, ?, ?)"
_VALID_ORDER = ("validation", "ABC123", 1, "NA", 0)
_FIELDS = (
    ("id", "ID must be a value the database can store."),
    ("sku", "SKU must be 6 to 16 characters long."),
    ("quantity", "Quantity must be between 1 and {maximum}."),
    ("region", f"Region must be one of {', '.join(REGIONS)}."),
    ("priority", "Priority must be 0, 1, or 2."),
)
_INVALID_VALUE = (sqlite3.IntegrityError, sqlite3.ProgrammingError, OverflowError, UnicodeError)
_QUANTITY_CHECK = re.compile(
    r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
    re.IGNORECASE,
)


def max_quantity() -> int:
    """Return the upper quantity bound from the warehouse schema."""
    return _quantity_limit(_SCHEMA.read_text(encoding="utf-8"))


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid orders with numbered IDs."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    full_chunks, remainder = divmod(order.quantity, limit)
    quantities = [limit] * full_chunks
    if remainder:
        quantities.append(remainder)

    parts = []
    for number, quantity in enumerate(quantities, start=1):
        part = replace(order, id=f"{order.id}-{number}", quantity=quantity)
        errors = validate_order(part)
        if errors:
            raise ValueError(" ".join(errors))
        parts.append(part)
    return parts


def _quantity_limit(schema: str) -> int:
    match = _QUANTITY_CHECK.search(schema)
    if match is None:
        raise ValueError("Expected a quantity BETWEEN constraint in the warehouse schema")
    return int(match.group(1))


def validate_order(order) -> list[str]:
    values = tuple(getattr(order, field) for field, _ in _FIELDS)
    schema = _SCHEMA.read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(schema)
        try:
            db.execute(_INSERT, values)
        except _INVALID_VALUE:
            db.rollback()
        else:
            return []

        # The schema checks each field independently. Probe each value to
        # report every error even though SQLite stops at the first failure.
        errors = []
        for index, (field, message) in enumerate(_FIELDS):
            candidate = list(_VALID_ORDER)
            candidate[index] = values[index]
            try:
                db.execute(_INSERT, candidate)
            except _INVALID_VALUE:
                if field == "quantity":
                    message = message.format(maximum=_quantity_limit(schema))
                errors.append(message)
            finally:
                db.rollback()
        return errors
