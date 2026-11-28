"""Helpers."""
import csv
import io
from typing import Iterable, List

from .models import Order

CSV_FIELDS = ("id", "sku", "quantity", "region", "priority")


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased.

    Does not check length or characters; use validate_order for that.
    """
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all orders (0 for an empty iterable)."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> List[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Only parses; it does not validate. Pass each result to validate_order.
    Raises ValueError for a missing or wrong header, or a non-integer quantity
    or priority (the message names the line).
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None or set(reader.fieldnames) != set(CSV_FIELDS):
        raise ValueError(
            f"CSV header must be {','.join(CSV_FIELDS)}, got {reader.fieldnames}"
        )
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(CSV_FIELDS)} fields")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except ValueError as exc:
            raise ValueError(f"line {line}: {exc}") from None
        orders.append(
            Order(
                id=row["id"],
                sku=row["sku"],
                quantity=quantity,
                region=row["region"],
                priority=priority,
            )
        )
    return orders
