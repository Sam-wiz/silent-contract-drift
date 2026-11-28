"""Helpers."""
import csv
from io import StringIO
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the order column header into ``Order`` objects."""
    reader = csv.DictReader(StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be: {','.join(expected)}")

    orders = []
    for line_number, row in enumerate(reader, start=2):
        if None in row or any(row[column] is None for column in expected):
            raise ValueError(f"CSV row {line_number} must have exactly five values")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError as exc:
            raise ValueError(f"CSV row {line_number} has a non-integer quantity or priority") from exc
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
