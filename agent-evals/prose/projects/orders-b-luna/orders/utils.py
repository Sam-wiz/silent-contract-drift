"""Helpers."""
import csv
from io import StringIO
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities across the provided orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with the order header into a list of ``Order`` objects."""
    expected_header = ["id", "sku", "quantity", "region", "priority"]
    reader = csv.DictReader(StringIO(text))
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
