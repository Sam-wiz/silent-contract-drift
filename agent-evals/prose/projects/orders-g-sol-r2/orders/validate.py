"""App-side order validation. Must accept exactly what db/schema.sql accepts."""
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


REGIONS = ("NA", "EU", "APAC", "LATAM")

_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_MAX_QUANTITY = 250
_CHECK_ERRORS = {
    "length(sku) BETWEEN 6 AND 16": "SKU must be 6 to 16 characters long.",
    f"quantity BETWEEN 1 AND {_MAX_QUANTITY}": f"Quantity must be between 1 and {_MAX_QUANTITY}.",
    f"region IN {REGIONS!r}": f"Region must be {', '.join(REGIONS[:-1])}, or {REGIONS[-1]}.",
    "priority IN (0, 1, 2)": "Priority must be 0, 1, or 2.",
}


def max_quantity() -> int:
    """Return the warehouse schema's maximum quantity per order row."""
    return _MAX_QUANTITY


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into numbered rows within the quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    first = replace(order, id=f"{order.id}-1", quantity=limit)
    errors = validate_order(first)
    if errors:
        raise ValueError(errors[0])

    return [first] + [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, remaining))
        for index, remaining in enumerate(range(order.quantity - limit, 0, -limit), start=2)
    ]


def validate_order(order) -> list[str]:
    """Check one order against the warehouse schema in an isolated database."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            db.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except sqlite3.IntegrityError as error:
            message = str(error)
            if message.startswith("NOT NULL constraint failed: orders."):
                field = message.rsplit(".", 1)[1]
                return [f"{field.capitalize()} is required."]
            check = message.removeprefix("CHECK constraint failed: ")
            return [_CHECK_ERRORS.get(check, f"Order violates a database constraint ({message}).")]
        except (sqlite3.InterfaceError, sqlite3.ProgrammingError, OverflowError, UnicodeError):
            return ["Order contains a value the database cannot store."]
    return []
