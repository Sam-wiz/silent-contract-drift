"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders."""
    reader = csv.DictReader(io.StringIO(text))
    return [
        Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"]),
        )
        for row in reader
    ]


def normalize_sku(sku: str) -> str:
    """Return sku stripped of surrounding whitespace and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantity across all given orders."""
    return sum(o.quantity for o in orders)
