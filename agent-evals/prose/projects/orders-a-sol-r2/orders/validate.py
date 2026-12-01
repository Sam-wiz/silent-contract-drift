"""App-side order validation using the warehouse schema."""

from contextlib import closing
from dataclasses import replace
from pathlib import Path
import re
import sqlite3

from .models import Order


_SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def _read_regions() -> tuple[str, ...]:
    """Read the region values from the warehouse CHECK constraint."""
    match = re.search(
        r"\bCHECK\s*\(\s*region\s+IN\s*\(([^)]*)\)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Warehouse schema is missing the region check")
    return tuple(re.findall(r"'([^']+)'", match[1]))


REGIONS = _read_regions()


def max_quantity() -> int:
    """Return the upper bound of the warehouse quantity constraint."""
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Warehouse schema is missing the quantity range check")
    return int(match[1])


def split_bulk(order: Order) -> list[Order]:
    """Split an order into rows within the warehouse quantity limit."""
    limit = max_quantity()
    if order.quantity <= limit:
        return [order]

    return [
        replace(order, id=f"{order.id}-{index}", quantity=min(limit, order.quantity - offset))
        for index, offset in enumerate(range(0, order.quantity, limit), start=1)
    ]


def validate_order(order) -> list[str]:
    """Return errors for inserting the order into an empty warehouse table."""
    with closing(sqlite3.connect(":memory:")) as db:
        db.executescript(_SCHEMA.read_text(encoding="utf-8"))
        try:
            db.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except sqlite3.IntegrityError as error:
            if str(error).startswith("CHECK constraint failed: region IN"):
                return [f"Region must be one of {', '.join(REGIONS)}"]
            return [f"Order violates a database constraint: {error}"]
        except (sqlite3.ProgrammingError, OverflowError, UnicodeEncodeError) as error:
            return [f"Order contains a value SQLite cannot store: {error}"]
    return []
