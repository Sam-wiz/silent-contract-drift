"""Helpers."""
from typing import Iterable, List
import csv
import io

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    A blank priority becomes 0. Values are not validated against the schema
    (use validate_order for that); non-integer quantity/priority raise
    ValueError naming the CSV line.
    """
    reader = csv.DictReader(io.StringIO(text))
    missing = [f for f in CSV_FIELDS if f not in (reader.fieldnames or [])]
    if missing:
        raise ValueError(f"CSV is missing column(s): {', '.join(missing)}")
    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if (row["priority"] or "").strip() else 0
        except (ValueError, TypeError):
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
