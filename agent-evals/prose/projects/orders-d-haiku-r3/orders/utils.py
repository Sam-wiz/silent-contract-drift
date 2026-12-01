"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

ORDER_CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of the quantities of all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with the header id,sku,quantity,region,priority into Orders.

    Raises ValueError naming the line for a wrong header, a row with the wrong
    number of columns, or a quantity/priority that is not an integer.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    if reader.fieldnames != ORDER_CSV_FIELDS:
        raise ValueError(
            f"header must be {','.join(ORDER_CSV_FIELDS)}, got {reader.fieldnames!r}"
        )
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(ORDER_CSV_FIELDS)} columns")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError as exc:
            raise ValueError(f"line {line}: quantity and priority must be integers") from exc
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
