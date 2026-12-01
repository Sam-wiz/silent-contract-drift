"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Values are passed through as-is (no stripping or case folding) so that
    validate_order sees exactly what was supplied. A blank priority becomes
    the default, 0. Raises ValueError on a wrong header or a non-integer
    quantity/priority; it does not check the schema's value constraints.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != CSV_FIELDS:
        raise ValueError(f"expected header {','.join(CSV_FIELDS)}, got {reader.fieldnames}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: wrong number of columns")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"] != "" else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders` (0 for an empty iterable)."""
    return sum(o.quantity for o in orders)
