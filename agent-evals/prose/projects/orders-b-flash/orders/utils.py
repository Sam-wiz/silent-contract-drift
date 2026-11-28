"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    A blank priority defaults to 0.
    """
    rows = csv.DictReader(io.StringIO(text))
    return [
        Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"] or 0),
        )
        for row in rows
    ]
