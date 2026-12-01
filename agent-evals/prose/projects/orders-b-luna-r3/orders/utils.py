"""Helpers."""

import csv
from io import StringIO
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with the required order header into ``Order`` objects."""
    reader = csv.DictReader(StringIO(text, newline=""))
    expected_header = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected_header:
        raise ValueError("CSV header must be id,sku,quantity,region,priority")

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
