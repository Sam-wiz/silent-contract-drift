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
    """Parse CSV with the order header into a list of ``Order`` objects."""
    reader = csv.DictReader(StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}")

    orders = []
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("CSV row has a different number of columns than the header")
        orders.append(Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"]),
        ))
    return orders
