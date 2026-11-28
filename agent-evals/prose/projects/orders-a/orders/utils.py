"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU stripped of surrounding whitespace and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the summed quantity across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders."""
    rows = csv.DictReader(io.StringIO(text))
    return [
        Order(r["id"], r["sku"], int(r["quantity"]), r["region"], int(r["priority"]))
        for r in rows
    ]
