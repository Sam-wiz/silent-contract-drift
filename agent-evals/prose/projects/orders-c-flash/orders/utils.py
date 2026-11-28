"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders."""
    rows = csv.DictReader(io.StringIO(text))
    return [
        Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row.get("priority") or 0),
        )
        for row in rows
        if row.get("id")
    ]
