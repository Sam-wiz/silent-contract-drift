"""Helpers."""
import csv
import io

from .models import Order


def orders_from_csv(text: str) -> list:
    """Parse CSV text with header id,sku,quantity,region,priority into Order objects."""
    rows = csv.DictReader(io.StringIO(text))
    return [
        Order(
            id=r["id"],
            sku=r["sku"],
            quantity=int(r["quantity"]),
            region=r["region"],
            priority=int(r["priority"] or 0),
        )
        for r in rows
    ]


def normalize_sku(sku: str) -> str:
    """Strip whitespace and uppercase a SKU."""
    return sku.strip().upper()


def total_units(orders: list) -> int:
    """Sum the quantity across a list of orders."""
    return sum(o.quantity for o in orders)
