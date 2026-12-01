"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text into orders, preserving their input order."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    header = ["id", "sku", "quantity", "region", "priority"]
    if next(rows, None) != header:
        raise ValueError(f"Expected CSV header {','.join(header)}")

    orders = []
    for row in rows:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"CSV line {rows.line_num} must contain five fields")
        order_id, sku, quantity, region, priority = row
        orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
    return orders
