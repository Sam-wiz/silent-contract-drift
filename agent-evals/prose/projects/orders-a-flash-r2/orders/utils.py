"""Helpers."""
import csv
from collections.abc import Iterable

from .models import Order


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header ``id,sku,quantity,region,priority`` into Orders."""
    return [Order(id=r["id"], sku=r["sku"], quantity=int(r["quantity"]),
                  region=r["region"], priority=int(r["priority"] or 0))
            for r in csv.DictReader(text.splitlines())]


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Sum the quantities of the given orders."""
    return sum(o.quantity for o in orders)
