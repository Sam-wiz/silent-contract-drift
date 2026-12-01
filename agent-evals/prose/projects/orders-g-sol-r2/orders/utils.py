"""Helpers."""
import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV rows into orders in their original order."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    header = next(rows, None)
    if header is None:
        return []
    if header != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    orders = []
    for row in rows:
        if row:
            order_id, sku, quantity, region, priority = row
            orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
    return orders
