"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the supplied orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV rows into orders, raising ValueError for malformed input."""
    rows = csv.reader(StringIO(text, newline=""), strict=True)
    header = ["id", "sku", "quantity", "region", "priority"]
    orders = []
    try:
        if next(rows, None) != header:
            raise ValueError(f"Expected CSV header {','.join(header)}")
        for row in rows:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"CSV line {rows.line_num} must have {len(header)} fields")
            order_id, sku, quantity, region, priority = row
            try:
                orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
            except ValueError as error:
                raise ValueError(
                    f"CSV line {rows.line_num} must have integer quantity and priority"
                ) from error
    except csv.Error as error:
        raise ValueError(f"Invalid CSV at line {rows.line_num} ({error})") from error
    return orders
