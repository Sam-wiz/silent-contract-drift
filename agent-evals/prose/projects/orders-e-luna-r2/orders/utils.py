"""Helpers."""
import csv
from io import StringIO
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with the order columns into a list of ``Order`` objects."""
    expected = ["id", "sku", "quantity", "region", "priority"]
    reader = csv.DictReader(StringIO(text))
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}")

    orders = []
    for row in reader:
        if None in row:
            raise ValueError("CSV row has more columns than the header")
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
