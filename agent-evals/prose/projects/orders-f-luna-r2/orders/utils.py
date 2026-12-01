"""Helpers."""
import csv
from io import StringIO
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV order rows with the standard order header."""
    rows = csv.DictReader(StringIO(text))
    return [
        Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"]),
        )
        for row in rows
    ]
