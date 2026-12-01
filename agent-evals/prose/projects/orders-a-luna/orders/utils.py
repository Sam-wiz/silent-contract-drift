"""Helpers."""

import csv
from io import StringIO
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with the order header into a list of ``Order`` objects."""
    expected_header = ["id", "sku", "quantity", "region", "priority"]
    reader = csv.reader(StringIO(text, newline=""))
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV must include the order header") from None
    if header != expected_header:
        raise ValueError(f"CSV header must be {','.join(expected_header)}")

    orders = []
    for row_number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(expected_header):
            raise ValueError(f"CSV row {row_number} must contain 5 fields")
        order_id, sku, quantity, region, priority = row
        orders.append(Order(order_id, sku, int(quantity), region, int(priority)))
    return orders
