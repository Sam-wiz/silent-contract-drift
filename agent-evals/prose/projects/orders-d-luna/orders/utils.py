"""Helpers."""

import csv
from io import StringIO
from typing import Iterable

from .models import Order


CSV_COLUMNS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Trim surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities in an iterable of orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV with the required order header into ``Order`` objects.

    Raises ``ValueError`` when the header or a row is malformed, or when a
    quantity or priority value is not an integer.
    """
    reader = csv.DictReader(StringIO(text))
    if tuple(reader.fieldnames or ()) != CSV_COLUMNS:
        raise ValueError("CSV header must be id,sku,quantity,region,priority")

    orders = []
    for line_number, row in enumerate(reader, start=2):
        if None in row or any(row[column] is None for column in CSV_COLUMNS):
            raise ValueError(f"CSV row {line_number} does not match the header")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError as exc:
            raise ValueError(f"CSV row {line_number} has a non-integer quantity or priority") from exc
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=priority,
            )
        )
    return orders
