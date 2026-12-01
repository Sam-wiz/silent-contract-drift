"""Helpers."""
from __future__ import annotations

import csv
import io
from typing import Iterable

from .models import Order

CSV_FIELDS = ["id", "sku", "quantity", "region", "priority"]


def normalize_sku(sku: str) -> str:
    """Return the SKU with surrounding whitespace removed and letters upper-cased."""
    return sku.strip().upper()


def total_units(orders: Iterable[Order]) -> int:
    """Return the sum of `quantity` across all orders."""
    return sum(o.quantity for o in orders)


def orders_from_csv(text: str) -> list[Order]:
    """Parse CSV text with header `id,sku,quantity,region,priority` into Orders.

    Only parses; it does not validate values beyond integer conversion.
    Raises ValueError on a missing column or a non-integer quantity/priority.
    """
    reader = csv.DictReader(io.StringIO(text))
    missing = [f for f in CSV_FIELDS if reader.fieldnames is None or f not in reader.fieldnames]
    if missing:
        raise ValueError(f"CSV header missing columns: {', '.join(missing)}")

    orders = []
    for row in reader:
        # line_num is the physical line of the row's end, which is what users see in an editor.
        where = f"line {reader.line_num}"
        try:
            quantity = int(row["quantity"])
            priority = int(row["priority"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{where}: quantity and priority must be integers") from exc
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
