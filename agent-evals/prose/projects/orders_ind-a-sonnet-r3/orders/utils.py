"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order

CSV_HEADER = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of ``quantity`` across the given orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Fields are taken as written (no stripping or case changes). An empty
    priority means the default, 0. Quantity and priority must be integers,
    otherwise ValueError names the row. Constraint checking is left to
    validate_order.
    """
    reader = csv.reader(io.StringIO(text))
    header = next(reader, None)
    if header is None or [h.strip() for h in header] != CSV_HEADER:
        raise ValueError(f"CSV header must be {','.join(CSV_HEADER)}")
    orders = []
    for row in reader:
        if not row:
            continue
        line = reader.line_num
        if len(row) != len(CSV_HEADER):
            raise ValueError(f"line {line}: expected {len(CSV_HEADER)} fields, got {len(row)}")
        id_, sku, quantity, region, priority = row
        try:
            qty = int(quantity)
            prio = int(priority) if priority.strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(id_, sku, qty, region, prio))
    return orders
