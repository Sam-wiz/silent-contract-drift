"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are kept as given (no sku normalization), so validate_order sees what
    the database would. A blank priority means the default (0). quantity and
    priority must be integers; otherwise ValueError names the line. Range and
    region checks are left to validate_order.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}")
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


def normalize_sku(sku: str) -> str:
    """Return the sku with surrounding whitespace removed and uppercased.

    Not applied by orders_from_csv or validate_order, which use skus as given.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders (0 if none)."""
    return sum(o.quantity for o in orders)
