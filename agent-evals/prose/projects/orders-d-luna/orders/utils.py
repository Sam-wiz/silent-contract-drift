"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with the order field header into a list of Orders."""
    reader = csv.DictReader(StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError("CSV header must be id,sku,quantity,region,priority")

    orders = []
    for row in reader:
        if None in row or any(row[field] is None for field in expected):
            raise ValueError("CSV row does not match the order header")
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=int(row["quantity"]),
                region=row["region"],
                priority=int(row["priority"]),
            )
        )
    return orders
