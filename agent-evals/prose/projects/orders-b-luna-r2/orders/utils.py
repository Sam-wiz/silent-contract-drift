"""Helpers."""

import csv
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: list[Order]) -> int:
    """Return the sum of the quantities in a collection of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse order rows from CSV text with the required order header."""
    reader = csv.DictReader(StringIO(text))
    expected_header = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected_header:
        raise ValueError(f"CSV header must be {','.join(expected_header)}")

    return [
        Order(
            id=row["id"],
            sku=row["sku"],
            quantity=int(row["quantity"]),
            region=row["region"],
            priority=int(row["priority"]),
        )
        for row in reader
    ]
