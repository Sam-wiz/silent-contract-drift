"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders.

    A missing or blank ``priority`` defaults to 0. Raises ``KeyError`` for a
    missing required column and ``ValueError`` for non-integer quantities.
    """
    orders = []
    for row in csv.DictReader(io.StringIO(text)):
        orders.append(Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"]) if row.get("priority") else 0,
        ))
    return orders
