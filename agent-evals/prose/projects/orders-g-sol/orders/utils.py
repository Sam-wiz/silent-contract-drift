"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum order quantities, returning zero for an empty iterable."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    if next(rows, None) != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority.")

    orders = []
    for row in rows:
        if not row:
            continue
        try:
            order_id, sku, quantity, region, priority = row
            order = Order(order_id, sku, int(quantity), region, int(priority))
        except ValueError as error:
            raise ValueError(f"Invalid order CSV record ending on line {rows.line_num}: {error}") from error
        orders.append(order)
    return orders
