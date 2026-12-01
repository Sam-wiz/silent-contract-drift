"""Helpers."""
from __future__ import annotations

import csv
import io
from typing import Iterable

from .models import Order
from .validate import validate_order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return `sku` with surrounding whitespace removed and letters uppercased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across `orders`."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    The header must name exactly those five columns, in any order. An empty
    priority cell takes the schema default of 0. Every row is checked with
    validate_order; the first invalid row raises ValueError with its line number.
    """
    reader = csv.DictReader(io.StringIO(text, newline=""))
    header = reader.fieldnames
    if header is None:
        raise ValueError("CSV is empty: missing header")
    if sorted(header) != sorted(CSV_FIELDS):
        raise ValueError(
            f"CSV header must be exactly {','.join(CSV_FIELDS)}, got {','.join(header)}"
        )

    orders = []
    for row in reader:
        line = reader.line_num
        try:
            quantity = int(row["quantity"])
            priority_cell = row["priority"].strip()
            priority = int(priority_cell) if priority_cell else 0
        except ValueError:
            raise ValueError(f"line {line}: quantity and priority must be integers") from None
        order = Order(
            id=row["id"],
            sku=row["sku"],
            quantity=quantity,
            region=row["region"],
            priority=priority,
        )
        errors = validate_order(order)
        if errors:
            raise ValueError(f"line {line}: " + "; ".join(errors))
        orders.append(order)
    return orders
