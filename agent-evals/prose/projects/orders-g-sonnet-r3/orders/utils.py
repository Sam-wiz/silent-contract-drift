"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text (header ``id,sku,quantity,region,priority``) into Orders.

    Values are parsed, not validated: run ``validate_order`` on the results.
    A blank priority becomes the default (0). Raises ValueError if the header
    is wrong or quantity/priority is not an integer.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}")
    orders = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"line {reader.line_num}: wrong number of columns")
        priority = row["priority"].strip()
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=int(row["quantity"]),
                region=row["region"],
                priority=int(priority) if priority else 0,
            )
        )
    return orders
