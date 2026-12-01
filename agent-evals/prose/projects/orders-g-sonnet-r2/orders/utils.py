"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are not normalized or validated (use validate_order for that); a
    blank priority becomes the default, 0. Non-integer quantity/priority raise
    ValueError naming the CSV line.
    """
    reader = csv.DictReader(io.StringIO(text))
    expected = ["id", "sku", "quantity", "region", "priority"]
    if reader.fieldnames != expected:
        raise ValueError(f"CSV header must be {','.join(expected)}; got {reader.fieldnames}")
    orders = []
    for row in reader:
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if (row["priority"] or "").strip() else 0
        except (TypeError, ValueError):
            raise ValueError(f"line {reader.line_num}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
