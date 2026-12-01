"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace stripped and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantity across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    A blank priority means the default (0). Values are not normalized or
    validated here (use validate_order); quantity and priority must be integers
    or ValueError is raised naming the line.
    """
    reader = csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ()) != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"].strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
