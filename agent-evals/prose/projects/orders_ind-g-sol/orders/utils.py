"""Helpers."""
import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and uppercase it."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the order header into a list of orders."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    header = next(rows, None)
    if header is None:
        return []
    if header != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    return [
        Order(order_id, sku, int(quantity), region, int(priority))
        for order_id, sku, quantity, region, priority in (row for row in rows if row)
    ]
