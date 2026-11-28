"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip leading and trailing whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse order rows from CSV, preserving their input order."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    header = ["id", "sku", "quantity", "region", "priority"]
    if next(rows, None) != header:
        raise ValueError(f"Expected CSV header {','.join(header)}.")

    orders = []
    for row in rows:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"CSV line {rows.line_num} must have five fields.")
        order_id, sku, quantity, region, priority = row
        try:
            order = Order(order_id, sku, int(quantity), region, int(priority))
        except ValueError as error:
            raise ValueError(
                f"CSV line {rows.line_num} requires integer quantity and priority."
            ) from error
        orders.append(order)
    return orders
