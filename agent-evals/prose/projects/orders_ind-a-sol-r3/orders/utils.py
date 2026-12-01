"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the order quantities."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse orders from CSV with the required header."""
    columns = ["id", "sku", "quantity", "region", "priority"]
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    orders = []
    try:
        if next(rows, None) != columns:
            raise ValueError(f"Expected CSV header {','.join(columns)}")

        for row in rows:
            if not row:
                continue
            if len(row) != len(columns):
                raise ValueError(f"CSV line {rows.line_num} must contain five fields")
            order_id, sku, quantity, region, priority = row
            try:
                quantity = int(quantity)
                priority = int(priority)
            except ValueError as error:
                raise ValueError(
                    f"CSV line {rows.line_num} requires integer quantity and priority"
                ) from error
            orders.append(Order(order_id, sku, quantity, region, priority))
    except csv.Error as error:
        raise ValueError(f"Invalid CSV at line {rows.line_num}: {error}") from error
    return orders
