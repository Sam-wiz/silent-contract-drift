"""App-side order validation against the warehouse schema."""
import re
import sqlite3
from contextlib import closing
from dataclasses import replace
from pathlib import Path

from .models import Order


_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
_REGION_CHECK = re.compile(r"\bregion\s+IN\s*\(([^)]*)\)", re.IGNORECASE)


def _schema_regions() -> tuple[str, ...]:
    match = _REGION_CHECK.search(_SCHEMA_PATH.read_text(encoding="utf-8"))
    if match is None:
        raise ValueError("Expected a region membership check in db/schema.sql.")
    return tuple(re.findall(r"'([^']*)'", match.group(1)))


REGIONS = _schema_regions()


def max_quantity() -> int:
    """Return the upper bound from the schema's quantity range check."""
    match = re.search(
        r"\bCHECK\s*\(\s*quantity\s+BETWEEN\s+\d+\s+AND\s+(\d+)\s*\)",
        _SCHEMA_PATH.read_text(encoding="utf-8"),
        re.IGNORECASE,
    )
    if match is None:
        raise ValueError("Expected a quantity range check in db/schema.sql.")
    return int(match.group(1))


def validate_order(order) -> list[str]:
    """Return database validation errors for an order considered on its own."""
    with closing(sqlite3.connect(":memory:")) as database:
        database.executescript(_SCHEMA_PATH.read_text(encoding="utf-8"))
        try:
            database.execute(
                "INSERT INTO orders (id, sku, quantity, region, priority) "
                "VALUES (?, ?, ?, ?, ?)",
                (order.id, order.sku, order.quantity, order.region, order.priority),
            )
        except sqlite3.IntegrityError as error:
            reason, _, detail = str(error).partition(": ")
            if reason == "CHECK constraint failed":
                if _REGION_CHECK.fullmatch(detail):
                    return [f"Order region must be one of {', '.join(REGIONS)}."]
                return [f"Order must satisfy this rule: {detail}."]
            if reason == "NOT NULL constraint failed":
                return [f"Order requires a value for {detail.removeprefix('orders.')}."]
            return [str(error)]
        except (sqlite3.ProgrammingError, OverflowError, UnicodeEncodeError) as error:
            return [f"Order contains a value the warehouse cannot store: {error}."]

    return []


def split_bulk(order: Order) -> list[Order]:
    """Split an oversized order into valid rows or raise ValueError."""
    limit = max_quantity()
    remaining = order.quantity
    if remaining <= limit:
        return [order]

    orders = []
    while remaining:
        quantity = min(remaining, limit)
        part = replace(order, id=f"{order.id}-{len(orders) + 1}", quantity=quantity)
        errors = validate_order(part)
        if errors:
            raise ValueError(f"Cannot split order {order.id!r}. " + " ".join(errors))
        orders.append(part)
        remaining -= quantity
    return orders
