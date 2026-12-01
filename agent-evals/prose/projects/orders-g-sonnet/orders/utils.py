"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU stripped of surrounding whitespace and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text (header `id,sku,quantity,region,priority`) into Orders.

    Values are kept as given (no stripping or case-folding) so that
    validate_order sees exactly what would reach the database. An empty
    priority cell means the default, 0. Non-integer quantity/priority raise
    ValueError naming the CSV line; constraint checking is left to
    validate_order.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_FIELDS:
        raise ValueError(f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} columns")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] != "" else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
