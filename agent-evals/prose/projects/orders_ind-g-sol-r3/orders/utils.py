"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip leading and trailing whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the order quantities."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV rows into orders in input order."""
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    if next(reader, None) != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    orders = []
    for row in reader:
        if not row:
            continue
        if len(row) != 5:
            raise ValueError(f"Expected five fields on CSV line {reader.line_num}")
        order_id, sku, quantity, region, priority = row
        orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
    return orders
