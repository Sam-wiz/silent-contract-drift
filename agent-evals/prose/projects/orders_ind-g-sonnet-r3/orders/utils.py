"""Helpers."""
import csv
import io
from typing import Iterable

from .models import Order


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of quantity across the given orders."""
    return sum(o.quantity for o in orders)


_CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header id,sku,quantity,region,priority into Orders.

    Values are taken as written (no SKU normalization, no validation); use
    validate_order on the results. A blank priority means the default, 0.
    Raises ValueError for a wrong header or a non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != _CSV_FIELDS:
        raise ValueError(f"header must be {','.join(_CSV_FIELDS)}, got {reader.fieldnames}")
    orders = []
    for row in reader:
        line = reader.line_num
        if None in row or None in row.values():
            raise ValueError(f"line {line}: expected {len(_CSV_FIELDS)} columns")
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"]) if row["priority"].strip() else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        orders.append(Order(row["id"], row["sku"], quantity, row["region"], priority))
    return orders
