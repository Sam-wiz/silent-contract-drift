"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantities across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    A blank priority means the default (0). Values are not validated against
    the schema (use validate_order); non-integer quantity/priority raise
    ValueError naming the line.
    """
    reader = csv.DictReader(io.StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: wrong number of fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"].strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
