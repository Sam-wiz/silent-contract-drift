"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase an SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders."""
    return [
        Order(row["id"], row["sku"], int(row["quantity"]), row["region"],
              int(row["priority"]) if row["priority"] else 0)
        for row in csv.DictReader(io.StringIO(text))
    ]
