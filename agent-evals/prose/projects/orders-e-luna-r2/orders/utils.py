"""Helpers."""

import csv
from io import StringIO
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with columns id, sku, quantity, region, priority into orders."""
    reader = csv.DictReader(StringIO(text))
    expected_fields = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected_fields:
        raise ValueError(f"CSV header must be {','.join(expected_fields)}")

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
