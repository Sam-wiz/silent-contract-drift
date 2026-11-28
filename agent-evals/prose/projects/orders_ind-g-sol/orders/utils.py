"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of all orders in an iterable."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse orders from CSV, retaining their input order."""
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    header = ["id", "sku", "quantity", "region", "priority"]
    if next(reader, None) != header:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority.")

    orders = []
    for row in reader:
        if not row:
            continue
        if len(row) != len(header):
            raise ValueError(f"Expected five fields on CSV line {reader.line_num}.")
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
            priority = int(priority)
        except ValueError as exc:
            raise ValueError(
                f"Quantity and priority must be integers on CSV line {reader.line_num}."
            ) from exc
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
