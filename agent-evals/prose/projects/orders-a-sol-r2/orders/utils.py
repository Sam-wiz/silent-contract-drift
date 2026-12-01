"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def orders_from_csv(text: str) -> list[Order]:
    """Parse order rows from CSV text."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    if next(rows, None) != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    orders = []
    for row in rows:
        if not row:
            continue
        if len(row) != 5:
            raise ValueError(f"Expected five fields in CSV row ending on line {rows.line_num}")
        order_id, sku, quantity, region, priority = row
        orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
    return orders


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)
