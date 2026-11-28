"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip leading and trailing whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the supplied orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse order rows with the required CSV header."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    if next(rows, None) != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    orders = []
    for row in rows:
        if not row:
            continue
        if len(row) != 5:
            raise ValueError(f"CSV line {rows.line_num} must contain five fields")
        order_id, sku, quantity, region, priority = row
        try:
            quantity_value = int(quantity)
            priority_value = int(priority)
        except ValueError as exc:
            raise ValueError(
                f"CSV line {rows.line_num} requires integer quantity and priority"
            ) from exc
        orders.append(Order(order_id, sku, quantity_value, region, priority_value))
    return orders
