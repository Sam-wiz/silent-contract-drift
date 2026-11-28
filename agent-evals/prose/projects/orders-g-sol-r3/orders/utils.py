"""Helpers."""

import csv
from collections.abc import Iterable
from io import StringIO

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip surrounding whitespace from a SKU and convert it to uppercase."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the supplied orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse order rows from CSV text, preserving their input order."""
    rows = csv.DictReader(StringIO(text, newline=""), strict=True)
    if rows.fieldnames != ["id", "sku", "quantity", "region", "priority"]:
        raise ValueError("Expected CSV header id,sku,quantity,region,priority")

    orders = []
    for row in rows:
        if None in row or None in row.values():
            raise ValueError(f"Expected five fields on CSV line {rows.line_num}")
        orders.append(
            Order(row["id"], row["sku"], int(row["quantity"]), row["region"], int(row["priority"]))
        )
    return orders
