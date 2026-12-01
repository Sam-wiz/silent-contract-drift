"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip leading and trailing whitespace and uppercase the SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities across an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the order header into a list of orders."""
    reader = csv.reader(StringIO(text, newline=""), strict=True)
    header = ["id", "sku", "quantity", "region", "priority"]
    if next(reader, None) != header:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority.")

    orders = []
    for row in reader:
        if not row:
            continue
        try:
            order_id, sku, quantity, region, priority = row
            orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
        except ValueError as error:
            raise ValueError(
                f"Invalid order ending on CSV line {reader.line_num}."
            ) from error
    return orders
