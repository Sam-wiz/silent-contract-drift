"""Helpers."""
import csv
from io import StringIO
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the standard header into a list of orders.

    Raises ValueError when the header, row width, or integer fields are invalid.
    """
    reader = csv.reader(StringIO(text))
    expected_header = ["id", "sku", "quantity", "region", "priority"]
    try:
        header = next(reader)
    except StopIteration:
        raise ValueError("CSV is missing the header") from None
    if header != expected_header:
        raise ValueError(f"CSV header must be {','.join(expected_header)}")

    orders = []
    for row_number, row in enumerate(reader, start=2):
        if not row:
            continue
        if len(row) != len(expected_header):
            raise ValueError(f"CSV row {row_number} must have 5 columns")
        order_id, sku, quantity, region, priority = row
        try:
            quantity = int(quantity)
            priority = int(priority)
        except ValueError as exc:
            raise ValueError(f"CSV row {row_number} has an invalid integer") from exc
        orders.append(Order(order_id, sku, quantity, region, priority))
    return orders
