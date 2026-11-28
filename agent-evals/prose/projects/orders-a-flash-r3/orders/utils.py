"""Helpers."""
import csv
import io
from collections.abc import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU trimmed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders."""
    return [
        Order(r["id"], r["sku"], int(r["quantity"]), r["region"], int(r["priority"]))
        for r in csv.DictReader(io.StringIO(text))
    ]
