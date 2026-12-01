"""Helpers."""

import csv
from io import StringIO
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities across orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the required order columns into Order objects."""
    reader = csv.DictReader(StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}")
    return [
        Order(row["id"], row["sku"], int(row["quantity"]), row["region"], int(row["priority"]))
        for row in reader
    ]
